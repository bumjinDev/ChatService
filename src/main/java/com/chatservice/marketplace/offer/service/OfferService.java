package com.chatservice.marketplace.offer.service;

// import java.time.Instant;   // 주석 처리한 접수순번로그와 획득순번로그에서만 사용한다
import java.util.List;
import java.util.stream.Collectors;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import com.chatservice.marketplace.common.error.BusinessException;
import com.chatservice.marketplace.common.error.ErrorCode;
import com.chatservice.marketplace.common.time.TimeRules;
import com.chatservice.marketplace.conversation.domain.Conversation;
import com.chatservice.marketplace.conversation.realtime.RealtimePublisher;
import com.chatservice.marketplace.conversation.realtime.event.OfferEvent;
import com.chatservice.marketplace.conversation.service.IConversationService;
import com.chatservice.marketplace.offer.PriceOfferRepository;
import com.chatservice.marketplace.offer.domain.AgreementStatus;
import com.chatservice.marketplace.offer.domain.OfferStatus;
import com.chatservice.marketplace.offer.domain.PriceOffer;
import com.chatservice.marketplace.offer.dto.OfferResponse;
import com.chatservice.marketplace.product.domain.Product;
import com.chatservice.marketplace.product.lock.ProductLock;
import com.chatservice.marketplace.product.lock.ProductLockRegistry;
import com.chatservice.marketplace.product.service.IProductService;
import com.chatservice.marketplace.reservation.dto.ReservationResponse;
import com.chatservice.marketplace.reservation.service.IReservationQueryService;
import com.chatservice.marketplace.reservation.service.IReservationService;
import com.chatservice.marketplace.testsupport.TradeTestLog;

@Service
public class OfferService implements IOfferService {

    private static final Logger logger = LoggerFactory.getLogger(OfferService.class);

    private final PriceOfferRepository priceOfferRepository;
    private final IConversationService conversationService;
    private final IProductService productService;
    private final IReservationService reservationService;
    private final IReservationQueryService reservationQueryService;
    private final IAgreementQueryService agreementQueryService;
    private final RealtimePublisher realtimePublisher;
    private final TimeRules timeRules;
    private final ProductLockRegistry productLockRegistry;
    private final TransactionTemplate transactionTemplate;

    public OfferService(PriceOfferRepository priceOfferRepository, IConversationService conversationService,
                        IProductService productService, IReservationService reservationService,
                        IReservationQueryService reservationQueryService, IAgreementQueryService agreementQueryService,
                        RealtimePublisher realtimePublisher, TimeRules timeRules,
                        ProductLockRegistry productLockRegistry, TransactionTemplate transactionTemplate) {
        this.priceOfferRepository = priceOfferRepository;
        this.conversationService = conversationService;
        this.productService = productService;
        this.reservationService = reservationService;
        this.reservationQueryService = reservationQueryService;
        this.agreementQueryService = agreementQueryService;
        this.realtimePublisher = realtimePublisher;
        this.timeRules = timeRules;
        this.productLockRegistry = productLockRegistry;
        this.transactionTemplate = transactionTemplate;
    }

    /*
     * 처리 순서(설계 6.8, 가격 제안 수량 설계안 5.1): 대화·참여자(404/403) → 구매 희망자인지(403 NOT_BUYER) → 판매 중인지(409) →
     * 금액 < 등록 가격(400) → 제안 수량 ≤ 구매 가능 수량(409 OFFER_QUANTITY_EXCEEDED) → 응답 대기 제안이 없는지(409) →
     * 수락된 제안의 합의가 예약 중·결제됨이 아닌지(409 OFFER_ALREADY_ACCEPTED) → 저장 → 판매자 세션에 OFFER 전달.
     * 합의가 만료되거나 해제된 수락 제안은 새 제안을 막지 않는다.
     * 수량 검사는 잠금 없이 조회한 구매 가능 수량으로 한다. 한 대화에 응답 대기 제안을 하나로 지키는 것도 순차 요청의 상태 검사다.
     * 동시 제안은 후속 과제다.
     */
    @Override
    @Transactional
    public OfferResponse propose(String memberId, Long conversationId, long amount, long quantity, String requestId) {
        Conversation conversation = conversationService.getForMember(memberId, conversationId);
        if (!conversation.isBuyer(memberId)) {
            throw new BusinessException(ErrorCode.NOT_BUYER);
        }
        Product product = productService.getProduct(conversation.getProductId());
        if (!product.isOnSale()) {
            throw new BusinessException(ErrorCode.PRODUCT_NOT_ON_SALE);
        }
        if (amount >= product.getPrice()) {
            throw BusinessException.invalidField("amount", "제안 금액은 개당 등록 가격보다 작아야 합니다.");
        }
        // 구매 희망자 자신에게 걸린 예약은 빼지 않은 구매 가능 수량과 비교한다.
        if (quantity > reservationQueryService.availableQuantity(product, memberId)) {
            throw new BusinessException(ErrorCode.OFFER_QUANTITY_EXCEEDED);
        }
        if (priceOfferRepository.existsByConversationIdAndStatus(conversationId, OfferStatus.PENDING)) {
            throw new BusinessException(ErrorCode.OFFER_PENDING_EXISTS);
        }
        boolean agreementInEffect = priceOfferRepository.findByConversationIdAndStatus(conversationId, OfferStatus.ACCEPTED)
                .stream()
                .map(agreementQueryService::statusOf)
                .anyMatch(status -> status == AgreementStatus.RESERVED || status == AgreementStatus.ORDERED);
        if (agreementInEffect) {
            throw new BusinessException(ErrorCode.OFFER_ALREADY_ACCEPTED);
        }
        PriceOffer offer = priceOfferRepository.save(PriceOffer.propose(conversationId, product.getProductId(),
                memberId, conversation.getSellerId(), amount, quantity, requestId, timeRules.now()));
        logger.info("[가격 제안] offerId={}, conversationId={}, memberId={}, quantity={}, status={}",
                offer.getOfferId(), conversationId, memberId, quantity, offer.getStatus());
        publish(offer, memberId);
        return OfferResponse.of(offer);
    }

    /**
     * 판매자가 가격 제안을 수락하거나 거절한다.
     *
     * 가격 제안·판매자·상품 검사를 모두 마친 뒤 가격 제안의 응답 상태와 응답 시각을 바꾼다.
     * 수락이면 같은 트랜잭션에서 가격 제안을 한 구매 희망자에게 제안 수량만큼 예약을 건다. 예약이 거절되면 수락도 반영되지 않는다.
     * 등록 가격과 상품의 남은 수량은 바꾸지 않는다. 가격 제안 이벤트는 커밋 후 전송된다.
     *
     * @param memberId 응답을 요청한 회원 ID(인증 정보에서 얻은 값)
     * @param offerId  응답할 가격 제안 ID
     * @param accept   수락이면 {@code true}, 거절이면 {@code false}
     * @return 응답한 가격 제안. 수락이면 함께 건 예약을 담는다
     * @throws BusinessException 다음 경우에 던지며, 이때 데이터는 변경되지 않는다.
     *           - {@code OFFER_NOT_FOUND}: 가격 제안이 없다
     *           - {@code NOT_SELLER}: 요청한 회원이 가격 제안을 받은 판매자가 아니다
     *           - {@code PRODUCT_NOT_FOUND}: 상품이 없다
     *           - {@code PRODUCT_NOT_ON_SALE}: 판매 종료된 상품이다
     *           - {@code OFFER_ALREADY_RESPONDED}: 이미 수락했거나 거절한 가격 제안이다
     *           - {@code CONVERSATION_NOT_FOUND}, {@code NOT_CONVERSATION_MEMBER}: 수락하려는데 가격 제안의 대화가 없거나 요청한 회원이 그 대화의 참여자가 아니다
     *           - {@code RESERVATION_ALREADY_ACTIVE}: 수락하려는데 같은 구매 희망자에게 만료 전인 예약이 이미 있다
     *           - {@code RESERVATION_QUANTITY_EXCEEDED}: 수락하려는데 제안 수량이 더 걸 수 있는 예약 수량보다 많다
     *           - {@code TRADE_WAIT_TIMEOUT}: 수락하려는데 최대 대기 시간 동안 락을 획득하지 못했다. 재고를 확인하지 않은 상태다
     */
    @Override
    public OfferResponse respond(String memberId, Long offerId, boolean accept) {
        // 수락은 같은 상품의 결제와 한 번에 한 건만 실행한다. 수락 요청에는 상품 ID 가 없으므로 가격 제안의 상품 ID 만 먼저 조회해 그 상품의 잠금 객체를 받는다. 없으면 OFFER_NOT_FOUND
        // 거절은 예약을 만들지 않으므로 상품의 잠금 객체를 쓰지 않는다. 다른 요청과 함께 쓰지 않는 새 잠금 객체로 락을 획득하므로 기다리지 않는다
        ProductLock productLock;
        Long productId = null;
        // 접수순번. 수락하는 요청 중 테스트 헤더가 있는 요청에만 부여하며, 획득순번로그에도 같은 값을 기록한다
        // long receivedSeq = 0;
        if (accept) {
            productId = priceOfferRepository.findProductIdByOfferId(offerId)
                    .orElseThrow(() -> new BusinessException(ErrorCode.OFFER_NOT_FOUND));
            productLock = productLockRegistry.lockOf(productId);
            // 락을 요청하기 직전, 획득한 직후, 해제하기 직전의 시각은 락 상태 로그 세 개로 확인하므로 잠금요구·잠금획득·잠금해제 로그는 기록하지 않는다. 해당 코드는 주석 처리해 둔다
            // TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "잠금요구",
            //         "상품ID", productId, "제안ID", offerId);
            // 접수 순서와 획득 순서는 대기열 로그로 구하므로 접수순번로그와 획득순번로그는 기록하지 않는다. 아래 코드는 주석 처리해 둔다
            // 접수순번은 락을 호출하기 전에 부여한다. 접수시각은 접수순번을 부여한 시각이고, 잠금모드는 잠금 객체에 실제로 적용된 모드다
            // receivedSeq = TradeTestLog.isActive() ? productLockRegistry.nextReceivedSequence(productId) : 0;
            // Instant receivedAt = timeRules.now();
            // 1~6차 잠금 모드 비교에 사용하는 접수순번로그를 기록한다
            // TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "접수순번로그",
            //         "상품ID", productId, "제안ID", offerId, "잠금모드", lockMode,
            //         "접수순번", receivedSeq, "접수시각", receivedAt);
        } else {
            productLock = new ProductLock(false);
        }
        // 잠금 객체에 실제로 적용된 모드. 락 상태 로그 세 개에 기록한다
        String lockMode = productLock.isFair() ? "공정" : "비공정";
        // 잠금 객체로 락을 획득한 뒤에 트랜잭션을 시작하고, 커밋이나 롤백이 끝난 뒤에 락을 해제한다.
        // 그래서 다음에 락을 획득하는 요청은 이 수락이 커밋한 예약이 반영된 수량으로 판단한다
        // 트랜잭션의 결과. 락을 해제하고 상태 이벤트를 보낸 뒤에 반환한다
        OfferResponse response;
        // 트랜잭션이 커밋까지 끝났는지 여부. 락해제상태로그의 거래결과로 기록한다
        boolean committed = false;
        // 락을 요청하기 직전의 락 상태와 대기열을 기록한다. 이 스레드는 아직 대기열에 없다.
        // 락을 보유하지 않은 상태에서 조회하므로 lock()을 실행하기 전에 보유 스레드와 대기열이 바뀔 수 있다. 경합 여부를 확인하는 참고 자료다
        if (accept && TradeTestLog.isActive()) {
            long stateQueryStartedAt = System.nanoTime();
            String ownerName = productLock.ownerName();
            int waitingCount = productLock.getQueueLength();
            long stateQueryNanos = System.nanoTime() - stateQueryStartedAt;
            long queueQueryStartedAt = System.nanoTime();
            List<Thread> waiting = productLock.waitingThreads();
            long queueQueryNanos = System.nanoTime() - queueQueryStartedAt;
            TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "락요청상태로그",
                    "상품ID", productId, "잠금모드", lockMode, "보유스레드", ownerName, "대기수", waitingCount, "조회시간ns", stateQueryNanos);
            TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "요청시대기열로그",
                    "상품ID", productId, "대기수", waiting.size(),
                    "대기열", waiting.isEmpty() ? "-" : waiting.stream().map(Thread::getName).collect(Collectors.joining(",")),
                    "조회시간ns", queueQueryNanos);
        }
        // [최대 대기 시간 적용 2026-12-31] 변경: 변경 전에는 productLock.lock()으로 제한 없이 기다렸다
        // 락을 획득한다. 다른 요청이 락을 보유하고 있으면 설정한 최대 대기 시간까지만 기다린다. 설정이 0이면 해제될 때까지 기다린다.
        // 최대 대기 시간 동안 획득하지 못하면 가격 제안을 바꾸지 않고 거절하므로, 판매자는 같은 가격 제안을 다시 수락할 수 있다.
        // 가격 제안을 거절하는 요청은 다른 요청과 함께 사용하지 않는 잠금 객체를 받으므로 기다리지 않고 획득한다
        long lockWaitStartedAt = System.nanoTime();
        if (!productLockRegistry.acquireForTrade(productLock)) {
            long lockWaitedMillis = (System.nanoTime() - lockWaitStartedAt) / 1_000_000;
            TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "락대기시간초과로그",
                    "상품ID", productId, "제안ID", offerId, "잠금모드", lockMode,
                    "제한시간ms", productLockRegistry.maxWaitMillis(), "기다린시간ms", lockWaitedMillis,
                    "보유스레드", productLock.ownerName(), "대기수", productLock.getQueueLength());
            throw new BusinessException(ErrorCode.TRADE_WAIT_TIMEOUT);
        }
        try {
            if (accept) {
                // 획득순번은 락을 획득한 직후, 락을 보유한 상태에서 부여하므로 번호의 순서가 실제 락 획득 순서와 같다. 획득시각은 획득순번을 부여한 시각이다
                // long acquiredSeq = TradeTestLog.isActive() ? productLockRegistry.nextAcquiredSequence(productId) : 0;
                // Instant acquiredAt = timeRules.now();
                // 락을 획득한 시각은 아래 락획득상태로그로 확인한다
                // TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "잠금획득",
                //         "상품ID", productId, "제안ID", offerId);
                // 1~6차 잠금 모드 비교에 사용하는 획득순번로그를 기록한다
                // TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "획득순번로그",
                //         "상품ID", productId, "제안ID", offerId,
                //         "접수순번", receivedSeq, "획득순번", acquiredSeq, "획득시각", acquiredAt);
                // 락을 획득한 직후의 락 상태와 대기열을 기록한다. 보유 스레드는 락을 획득한 이 스레드다.
                // 직전에 락을 보유한 요청의 해제시대기열로그에서 맨 앞에 있던 스레드가 이 대기열의 맨 앞에도 있으면, 이 요청이 그 스레드를 추월한 것이다
                if (TradeTestLog.isActive()) {
                    long stateQueryStartedAt = System.nanoTime();
                    String ownerName = productLock.ownerName();
                    int waitingCount = productLock.getQueueLength();
                    long stateQueryNanos = System.nanoTime() - stateQueryStartedAt;
                    long queueQueryStartedAt = System.nanoTime();
                    List<Thread> waiting = productLock.waitingThreads();
                    long queueQueryNanos = System.nanoTime() - queueQueryStartedAt;
                    TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "락획득상태로그",
                            "상품ID", productId, "잠금모드", lockMode, "보유스레드", ownerName, "대기수", waitingCount, "조회시간ns", stateQueryNanos);
                    TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "획득시대기열로그",
                            "상품ID", productId, "대기수", waiting.size(),
                            "대기열", waiting.isEmpty() ? "-" : waiting.stream().map(Thread::getName).collect(Collectors.joining(",")),
                            "조회시간ns", queueQueryNanos);
                }
            }
            try {
                // 트랜잭션을 시작해 아래 본문을 실행한다. 본문이 정상으로 끝나면 커밋하고, 예외가 나오면 롤백한다
                response = transactionTemplate.execute(status -> {
                    if (accept) {
                        TradeTestLog.registerTransactionEnd(logger, "가격 제안 수락", "OfferService.java", "respond",
                                "제안ID", offerId);
                    }
                    try {
                        // 가격 제안 조회(테이블 "PRICE_OFFER"). 없으면 OFFER_NOT_FOUND
                        PriceOffer offer = priceOfferRepository.findById(offerId)
                                .orElseThrow(() -> new BusinessException(ErrorCode.OFFER_NOT_FOUND));
                        if (accept) {
                            TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "수락시작",
                                    "상품ID", offer.getProductId(), "제안ID", offer.getOfferId(), "대화ID", offer.getConversationId(),
                                    "판매자ID", offer.getSellerId(), "구매자ID", offer.getBuyerId(),
                                    "요청수량", offer.getQuantity(), "제안상태", offer.getStatus());
                        }
                        // 가격 제안을 받은 판매자 본인만 응답할 수 있다
                        if (!offer.getSellerId().equals(memberId)) {
                            throw new BusinessException(ErrorCode.NOT_SELLER);
                        }
                        // 상품 조회(테이블 "PRODUCT"). 없으면 PRODUCT_NOT_FOUND
                        Product product = productService.getProduct(offer.getProductId());
                        // 판매 종료 상품의 가격 제안에는 응답할 수 없다
                        if (!product.isOnSale()) {
                            throw new BusinessException(ErrorCode.PRODUCT_NOT_ON_SALE);
                        }
                        // 이미 수락했거나 거절한 가격 제안에는 다시 응답할 수 없다
                        if (!offer.isPending()) {
                            throw new BusinessException(ErrorCode.OFFER_ALREADY_RESPONDED);
                        }

                        /* 응답이 안되는 기준을 전부 통과 후에 실제로 가격 제안 상태를 바꾸는 위치 */


                        OfferStatus before = offer.getStatus(); // 로깅용 - 바꾸기 전 가격 제안 상태
                        // 가격 제안 상태 변경(테이블 "PRICE_OFFER") : 수락이면 ACCEPTED, 거절이면 REJECTED 로 바꾸고 응답 시각을 기록한다. 엔티티 필드만 바꾸며 UPDATE 는 flush 때 실행된다
                        offer.respond(accept, timeRules.now());

                        logger.info("[가격 제안 응답] offerId={}, memberId={}, {} -> {}", offerId, memberId, before, offer.getStatus());

                        // 응답에 담을 예약 내용. 수락일 때만 채우고 거절이면 null 이다
                        ReservationResponse reservation = null;

                        /* 현재 요청이 예약에 대한 수락이라면 하나의 트랜잭션에서 대화 내역 조회 -> 같은 상품에 대해 기존 예약 점유 여부 확인 -> 예약 점유 가능 수량 확인 -> 예약 내역(수량 점유) 생성 과정 전체를 수행 */
                        if (accept) {
                            // 예약 내역 데이터 생성(테이블 "RESERVATION") : 가격 제안을 한 구매 희망자에게 제안 수량만큼 예약을 건다. 예약이 거절되면 이 수락도 롤백된다
                            /* memberID : 컨트롤러에서부터 받은 이 제안을 수락하는 당사자인 판매자 ID
                            *  Price_offer 테이블 Entity 속성 값 3 개
                            *   - conversationId : 이 가격 제안이 등록된 대화 ID(컬럼 CONVERSATION_ID). 예약 생성에서 이 대화를 조회해서 상품과, 예약을 받을 구매 희망자를 알아낸다
                            *   - quantity : 구매 희망자가 제안한 수량(컬럼 QUANTITY). 예약 생성에서 더 걸 수 있는 예약 수량과 비교하고, 통과하면 이 수량만큼 예약한다
                            *   - offerId : 지금 수락하는 가격 제안 ID(컬럼 OFFER_ID). 예약 내역에 이 예약을 만든 가격 제안으로 저장한다
                            * */
                            reservation = reservationService.reserve(memberId,
                                    offer.getConversationId(), offer.getQuantity(), offer.getOfferId());
                        }

                        // 대화 상대(구매 희망자)의 세션에 보낼 가격 제안 이벤트를 등록한다. 실제 전송은 커밋 후에 한다
                        publish(offer, memberId);
                        // 메서드가 반환되면 트랜잭션이 커밋된다
                        if (accept) {
                            TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "커밋전",
                                    "제안ID", offer.getOfferId(), "제안상태", offer.getStatus(),
                                    "예약ID", reservation.reservationId(), "예약수량", reservation.quantity());
                        }
                        return OfferResponse.of(offer, reservation);
                    } catch (RuntimeException e) {
                        TradeTestLog.recordFailure(e);   // 업무 오류이면 오류 코드, 그 밖의 예외이면 예외 이름
                        throw e;                         // 같은 예외를 그대로 다시 던짐
                    }
                });
                committed = true;
            } finally {
                if (accept) {
                    // 락을 해제하기 직전의 시각은 아래 락해제상태로그로 확인한다
                    // TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "잠금해제",
                    //         "상품ID", productId, "제안ID", offerId);
                    // 락을 해제하기 직전의 락 상태와 대기열을 기록한다. 커밋이나 롤백이 끝난 뒤이며, 수락이 성공했을 때와 예외로 끝났을 때 모두 기록한다.
                    // 대기열에 스레드가 있는데 다음에 락을 획득한 스레드가 맨 앞 스레드가 아니면 추월이다.
                    // 거래결과는 커밋까지 끝났으면 성립, 그 밖에는 거절이다. 거래가능수량은 이 요청이 락을 획득한 뒤 수량을 판단할 때 사용한 값이고, 판단하기 전에 거절됐으면 - 이다
                    // 로그의 순서가 실제 순서와 같도록 락을 보유한 상태에서 기록한다. 그래서 로그를 출력하는 시간이 락 보유 시간에 포함된다
                    if (TradeTestLog.isActive()) {
                        long stateQueryStartedAt = System.nanoTime();
                        String ownerName = productLock.ownerName();
                        int waitingCount = productLock.getQueueLength();
                        long stateQueryNanos = System.nanoTime() - stateQueryStartedAt;
                        long queueQueryStartedAt = System.nanoTime();
                        List<Thread> waiting = productLock.waitingThreads();
                        long queueQueryNanos = System.nanoTime() - queueQueryStartedAt;
                        TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "락해제상태로그",
                                "상품ID", productId, "잠금모드", lockMode, "보유스레드", ownerName, "대기수", waitingCount,
                                "거래결과", committed ? "성립" : "거절", "거절사유", committed ? "-" : TradeTestLog.failureReason(),
                                "거래가능수량", TradeTestLog.calculatedAvailable(), "조회시간ns", stateQueryNanos);
                        TradeTestLog.event(logger, "가격 제안 수락", "OfferService.java", "respond", "해제시대기열로그",
                                "상품ID", productId, "대기수", waiting.size(),
                                "대기열", waiting.isEmpty() ? "-" : waiting.stream().map(Thread::getName).collect(Collectors.joining(",")),
                                "조회시간ns", queueQueryNanos);
                    }
                }
            }
        } finally {
            // 커밋이나 롤백이 끝나고 락 해제 직전 로그까지 기록한 뒤 락을 해제한다. 수락이나 거절이 성공했을 때와 예외로 끝났을 때 모두 해제한다
            productLock.unlock();
        }
        // 수락이 커밋된 뒤, 락을 해제한 상태에서 상품의 모든 대화에 상태 이벤트를 보낸다. 롤백되면 예외가 위로 전달되어 여기까지 오지 않는다.
        // 그 사이 다른 요청이 커밋한 거래도 반영되도록 상품을 다시 조회한다. 거래는 이미 커밋되었으므로 전송에 실패해도 기록만 하고 응답은 그대로 반환한다
        if (accept) {
            try {
                conversationService.publishStateToProductConversations(productService.getProduct(productId));
            } catch (RuntimeException e) {
                logger.warn("[실시간 전달] 상태 이벤트 전송 실패 productId={}, reason={}", productId, e.getMessage());
            }
        }
        return response;
    }

    @Override
    @Transactional(readOnly = true)
    public PriceOffer acceptedOfferFor(Long offerId, Long productId, String buyerId) {
        /* 가격 제안 테이블(테이블 - PRICE_OFFER) 에서 제품 아이디와 구매자 ID 그리고 그 제안에 대한 수락 여부(PENDING : 수락 혹은 거부 대기중, ACCEPTED : 수락, REJECTED : 거부)를 확인해서 수락한 데이터만 가져오기 */
        return priceOfferRepository.findById(offerId)                                // PRICE_OFFER 테이블에서 ID 값으로 가져오기
                .filter(PriceOffer::isAccepted)                                      // 수락한 제안만 필터링해서 가져오기
                .filter(offer -> offer.getProductId().equals(productId))    // 판매자 ID 으로 필터링 해서 가져오기
                .filter(offer -> offer.getBuyerId().equals(buyerId))        // 구매자 ID 으로 필터링 해서 가져오기
                .orElseThrow(() -> new BusinessException(ErrorCode.INVALID_OFFER_SELECTION));
    }

    private void publish(PriceOffer offer, String actorId) {
        // 가격 제안의 대화에 OFFER 이벤트를 보낸다. 요청한 회원(actorId)의 세션에는 보내지 않는다. 실제 전송은 커밋 후에 한다
        realtimePublisher.publish(offer.getConversationId(),
                OfferEvent.of(offer.getOfferId(), offer.getConversationId(), offer.getAmount(), offer.getQuantity(),
                        offer.getStatus().name(), offer.getCreatedAt(), offer.getRespondedAt()),
                actorId);
    }
}

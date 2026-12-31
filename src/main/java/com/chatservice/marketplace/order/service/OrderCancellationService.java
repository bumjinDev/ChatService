package com.chatservice.marketplace.order.service;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.Supplier;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import com.chatservice.marketplace.common.error.BusinessException;
import com.chatservice.marketplace.common.error.ErrorCode;
import com.chatservice.marketplace.common.time.TimeRules;
import com.chatservice.marketplace.conversation.service.IConversationService;
import com.chatservice.marketplace.order.PurchaseOrderRepository;
import com.chatservice.marketplace.order.ShipmentRepository;
import com.chatservice.marketplace.order.domain.OrderEnums.CancelledBy;
import com.chatservice.marketplace.order.domain.OrderEnums.ShippingStatus;
import com.chatservice.marketplace.order.domain.OrderEnums.TradeStatus;
import com.chatservice.marketplace.order.domain.PurchaseOrder;
import com.chatservice.marketplace.product.domain.Product;
import com.chatservice.marketplace.product.lock.ProductLock;
import com.chatservice.marketplace.product.lock.ProductLockRegistry;
import com.chatservice.marketplace.product.service.IProductService;
import com.chatservice.marketplace.reservation.service.IReservationService;
import com.chatservice.marketplace.testsupport.PausePoint;
import com.chatservice.marketplace.testsupport.TestPause;
import com.chatservice.marketplace.testsupport.TradeTestLog;
import com.chatservice.marketplace.wallet.domain.BalanceTransactionType;
import com.chatservice.marketplace.wallet.service.IWalletService;

@Service
public class OrderCancellationService implements IOrderCancellationService {

    /** 자동 취소의 취소 사유 고정값(설계 4.2 CANCEL_REASON). */
    public static final String AUTO_CANCEL_REASON = "SHIPMENT_DEADLINE_EXPIRED";

    private static final Logger logger = LoggerFactory.getLogger(OrderCancellationService.class);

    private final PurchaseOrderRepository purchaseOrderRepository;
    private final ShipmentRepository shipmentRepository;
    private final IWalletService walletService;
    private final IConversationService conversationService;
    private final IProductService productService;
    private final IReservationService reservationService;
    private final TransactionTemplate transactionTemplate;
    private final TimeRules timeRules;
    private final TestPause testPause;
    // [주문 취소 상품 락 적용 2026-12-31] 추가: 결제·수락과 같은 잠금 객체를 사용하기 위한 의존성. 생성자로 주입받는다
    private final ProductLockRegistry productLockRegistry;

    public OrderCancellationService(PurchaseOrderRepository purchaseOrderRepository,
                                    ShipmentRepository shipmentRepository, IWalletService walletService,
                                    IConversationService conversationService, IProductService productService,
                                    IReservationService reservationService,
                                    TransactionTemplate transactionTemplate, TimeRules timeRules, TestPause testPause,
                                    ProductLockRegistry productLockRegistry) {
        this.purchaseOrderRepository = purchaseOrderRepository;
        this.shipmentRepository = shipmentRepository;
        this.walletService = walletService;
        this.conversationService = conversationService;
        this.productService = productService;
        this.reservationService = reservationService;
        this.transactionTemplate = transactionTemplate;
        this.timeRules = timeRules;
        this.testPause = testPause;
        this.productLockRegistry = productLockRegistry;
    }

    /*
     * 처리 순서(설계 6.12): 주문(404) → 당사자(403) → 최종 상태면 409 TRADE_ALREADY_FINALIZED →
     * 발송 대기가 아니면 409 ORDER_ALREADY_SHIPPED(보류 주문은 배송 완료 뒤라 여기서 거절) → 공통 취소 처리.
     * 이미 취소한 주문을 다시 취소하면 상태 검사에서 거절되므로 순차 요청에서는 반환이 반복되지 않는다.
     */
    @Override
    public void cancelByParty(String memberId, Long orderId, String reason) {
        // [주문 취소 상품 락 적용 2026-12-31] 변경: 메서드의 @Transactional을 제거하고, 락을 획득한 뒤 트랜잭션을 시작한다. 기존 본문은 checkAndCancelByParty로 옮겼다
        // 취소 요청에는 상품 ID가 없으므로 주문의 상품 ID를 먼저 조회해 락을 획득할 상품을 정한다. 주문이 없으면 404로 거절한다.
        Long productId = purchaseOrderRepository.findProductIdByOrderId(orderId)
                .orElseThrow(() -> new BusinessException(ErrorCode.ORDER_NOT_FOUND));
        cancelWithProductLock(productId, () -> {
            checkAndCancelByParty(memberId, orderId, reason);
            return true;
        });
    }

    // [주문 취소 상품 락 적용 2026-12-31] 이동: 변경 전 cancelByParty의 본문이다. 내용은 바꾸지 않았다
    /** 당사자 취소의 조건을 검사하고 취소한다. 상품 락을 획득한 뒤 시작한 트랜잭션 안에서 실행한다. */
    private void checkAndCancelByParty(String memberId, Long orderId, String reason) {
        // 주문을 조회한다. 주문이 없으면 404로 거절한다.
        PurchaseOrder order = purchaseOrderRepository.findById(orderId)
                .orElseThrow(() -> new BusinessException(ErrorCode.ORDER_NOT_FOUND));
        // 겹침 재현 테스트의 중지 위치 1(주문 조회 직후). 테스트 설정이 꺼져 있거나 테스트 헤더가 없는 요청은 그대로 진행한다.
        testPause.reach(PausePoint.ORDER_READ);
        // 요청한 회원이 이 주문의 구매자나 판매자가 아니면 403으로 거절한다.
        if (!order.isParty(memberId)) {
            throw new BusinessException(ErrorCode.NOT_TRADE_PARTY);
        }
        // 주문 상태가 이미 최종 상태이면 409로 거절한다. - 현재 api 에서 상태 바꾸는 위치는 210 줄(order.cancel(by, reason, now)) 후 flush -> commit 하는 순간(메소드 끝나는 지점))
        if (order.isFinalized()) {
            // 호출 흐름: OrderCancellationService.cancelByParty() → PurchaseOrder.isFinalized() → TradeStatus.isFinal()
            throw new BusinessException(ErrorCode.TRADE_ALREADY_FINALIZED);
            /*
             * 최종 상태로 판단하는 TRADE_STATUS 값
             * - COMPLETED: 정상 완료
             * - REFUNDED: 환불 완료
             * - CANCELLED: 취소 완료
             * IN_PROGRESS(진행 중)와 ON_HOLD(보류)는 이 검사를 통과한다.
             */
        }
        // 배송 상태가 발송 대기(WAITING_SHIPMENT)가 아니면 409로 거절한다.
        // ON_HOLD 주문은 배송 완료(DELIVERED) 상태이므로 여기서 거절된다.
        if (order.getShippingStatus() != ShippingStatus.WAITING_SHIPMENT) {
            throw new BusinessException(ErrorCode.ORDER_ALREADY_SHIPPED);
            /*
             * 거절하는 SHIPPING_STATUS 값
             * - SHIPPING: 배송 중
             * - DELIVERED: 배송 완료
             * WAITING_SHIPMENT(발송 대기)만 이 검사를 통과한다.
             */
        }
        // 주문 취소 : 요청자가 구매자이면 BUYER, 판매자이면 SELLER를 취소 주체로 넘겨 공통 취소 처리를 실행한다. - 요구사항 명세서에 구매자 판매자 모두 가능 명시됨
        cancel(order, order.isBuyer(memberId) ? CancelledBy.BUYER : CancelledBy.SELLER, reason, timeRules::now);
    }

    /**
     * 발송 기한이 지나도록 발송 정보가 등록되지 않은 주문을 찾아 자동 취소한다.
     *
     * 처리 흐름:
     *   1. 진행 중(IN_PROGRESS)·발송 대기(WAITING_SHIPMENT)이고 발송 기한이 {@code now} 이하인 주문의 ID 목록을 조회한다. 이 조회는 트랜잭션 밖에서 실행한다.
     *   2. 주문 ID마다 {@link #cancelWithProductLock}으로 상품 락을 획득하고 새 트랜잭션을 열어 {@link #cancelIfStillExpired}를 실행한다.
     *   3. 한 건에서 예외가 발생하면 그 건의 트랜잭션만 롤백하고 오류 로그를 남긴 뒤 다음 건을 처리한다.
     *   4. 대상 건수와 취소한 건수를 로그로 남긴다.
     *
     * 이 메서드에는 {@code @Transactional}이 없다. 그래서 2번의 트랜잭션은 주문마다 독립적으로 커밋되거나 롤백된다.
     * 실패한 주문은 상태가 바뀌지 않으므로 다음 실행에서 다시 대상이 된다. 실패한 주문의 재처리·복구 정책은 명세에 없다.
     * 여러 인스턴스에서 동시에 실행되는 경우의 제어는 구현되어 있지 않다.
     *
     * @param now 대상 조회와 상태 재확인에 사용할 현재 시각. {@code TradeScheduler.runJob}이 전달한다.
     * @return 이번 실행에서 취소한 주문 수
     */
    @Override
    public int cancelExpiredUnshipped(Instant now) {
        // 1. 취소 대상 주문 ID 목록 조회. 트랜잭션 밖에서 실행하며 잠금을 걸지 않는다.
        //    호출 흐름: PurchaseOrderRepository.findIdsByDeadlinePassed()
        List<Long> targets = purchaseOrderRepository.findIdsByDeadlinePassed(
                TradeStatus.IN_PROGRESS, ShippingStatus.WAITING_SHIPMENT, now);
        int processed = 0;  // 단순 로깅 : 작업 끝난 후 몇 개의 주문 건이 발송 기간이 지나서 취소가 되었는지 확인.
        for (Long orderId : targets) {
            try {
                // 2. 주문마다 상품 락을 획득하고 새 트랜잭션에서 상태를 다시 확인해 취소한다. 콜백이 정상 종료하면 커밋하고, 예외를 던지면 롤백한다.
                //    호출 흐름: PurchaseOrderRepository.findProductIdByOrderId() → cancelWithProductLock() → cancelIfStillExpired() → cancel()
                // [주문 취소 상품 락 적용 2026-12-31] 변경: 변경 전에는 락 없이 transactionTemplate.execute(status -> cancelIfStillExpired(orderId, now))를 바로 실행했다
                Optional<Long> productId = purchaseOrderRepository.findProductIdByOrderId(orderId);
                if (productId.isPresent()
                        && cancelWithProductLock(productId.get(), () -> cancelIfStillExpired(orderId, now))) {
                    processed++;
                }
            } catch (RuntimeException e) {
                // 3. 한 건의 실패는 오류 로그만 남기고 다음 건으로 넘어간다. 이 건의 트랜잭션은 이미 롤백되었다.
                logger.error("[미발송 자동 취소] 처리 실패 orderId={}, reason={}", orderId, e.getMessage());
            }
        }
        // 4. 대상 건수와 취소한 건수 기록
        logger.info("[미발송 자동 취소] 대상={}, 처리={}", targets.size(), processed);
        return processed;
    }

    // [주문 취소 상품 락 적용 2026-12-31] 추가: 당사자 취소와 자동 취소가 함께 사용하는 락과 트랜잭션 처리
    /**
     * 상품 락을 획득한 뒤 새 트랜잭션에서 취소를 실행하고, 커밋이나 롤백이 끝난 뒤 락을 해제한다.
     *
     * 결제와 가격 제안 수락이 사용하는 것과 같은 잠금 객체를 사용하므로, 같은 상품의 결제, 수락, 취소는 한 건씩 실행된다.
     * 취소가 상품을 조회하기 전에 락을 획득하므로, 먼저 커밋된 결제가 반영된 남은 수량에 주문 수량을 더한다.
     * 상태 이벤트는 결제와 같이 락을 해제한 뒤에 보낸다. 이벤트를 만드는 시간이 락 보유 시간에 포함되지 않게 하기 위해서다.
     *
     * @param productId    취소할 주문의 상품 ID
     * @param cancellation 트랜잭션 안에서 실행할 취소. 취소했으면 {@code true}, 건너뛰었으면 {@code false}를 반환한다
     * @return 취소하고 커밋했으면 {@code true}
     */
    private boolean cancelWithProductLock(Long productId, Supplier<Boolean> cancellation) {
        ProductLock productLock = productLockRegistry.lockOf(productId);
        boolean cancelled = false;
        // [주문 취소 락 로그 추가 2026-12-31] 락을 요청하기 직전, 획득한 직후, 해제하기 직전의 락 상태를 결제와 같은 형식으로 기록한다. 테스트 헤더가 있는 요청에만 기록한다
        logLockState(productLock, productId, "락요청상태로그");
        productLock.lock();
        try {
            logLockState(productLock, productId, "락획득상태로그");
            cancelled = Boolean.TRUE.equals(transactionTemplate.execute(status -> cancellation.get()));
        } catch (RuntimeException e) {
            TradeTestLog.recordFailure(e);   // 락해제상태로그의 거절사유로 기록한다
            throw e;
        } finally {
            try {
                logLockState(productLock, productId, "락해제상태로그",
                        "거래결과", cancelled ? "성립" : "거절", "거절사유", cancelled ? "-" : TradeTestLog.failureReason());
            } finally {
                productLock.unlock();
            }
        }
        if (cancelled) {
            // [주문 취소 상품 락 적용 2026-12-31] 이동: 변경 전에는 공통 취소 처리(cancel)의 마지막, 커밋 전에 실행했다
            // 취소는 이미 커밋되었으므로 전송에 실패해도 기록만 한다.
            try {
                conversationService.publishStateToProductConversations(productService.getProduct(productId));
            } catch (RuntimeException e) {
                logger.warn("[실시간 전달] 상태 이벤트 전송 실패 productId={}, reason={}", productId, e.getMessage());
            }
        }
        return cancelled;
    }

    // [주문 취소 락 로그 추가 2026-12-31] 추가: 락 상태 로그 한 줄을 기록한다
    /**
     * 현재 락 상태를 거래 정합성 테스트의 공통 형식으로 기록한다. 테스트 요청이 아니면 아무것도 하지 않는다.
     *
     * @param productLock 상품의 잠금 객체
     * @param productId   상품 ID
     * @param stage       단계. 락요청상태로그, 락획득상태로그, 락해제상태로그 가운데 하나
     * @param extraItems  추가로 기록할 항목. 이름과 내용을 번갈아 넣는다
     */
    private void logLockState(ProductLock productLock, Long productId, String stage, Object... extraItems) {
        if (!TradeTestLog.isActive()) {
            return;
        }
        long stateQueryStartedAt = System.nanoTime();
        String ownerName = productLock.ownerName();
        int waitingCount = productLock.getQueueLength();
        long stateQueryNanos = System.nanoTime() - stateQueryStartedAt;
        List<Object> items = new ArrayList<>(List.of("상품ID", productId, "잠금모드", productLock.isFair() ? "공정" : "비공정",
                "보유스레드", ownerName, "대기수", waitingCount));
        items.addAll(List.of(extraItems));
        items.addAll(List.of("조회시간ns", stateQueryNanos));
        TradeTestLog.event(logger, "주문 취소", "OrderCancellationService.java", "cancelWithProductLock", stage, items.toArray());
    }

    /**
     * 주문이 아직 미발송 자동 취소 조건을 만족하는지 다시 확인하고, 만족하면 취소한다.
     *
     * 처리 흐름:
     *   1. 주문을 다시 조회한다.
     *   2. 다음 중 하나라도 해당하면 취소하지 않고 {@code false}를 반환한다.
     *      - 주문이 없다.
     *      - 거래 상태가 진행 중(IN_PROGRESS)이 아니다. 대상 조회 뒤에 당사자 취소 등으로 상태가 바뀐 경우다.
     *      - 배송 상태가 발송 대기(WAITING_SHIPMENT)가 아니다. 대상 조회 뒤에 발송이 등록된 경우다.
     *      - 현재 시각이 발송 기한 전이다.
     *      - 발송 정보(SHIPMENT) 행이 있다. 요구사항은 발송 정보 등록 여부로 발송을 판단한다.
     *   3. 취소 주체 {@code SYSTEM}, 취소 사유 {@link #AUTO_CANCEL_REASON}으로 {@link #cancel}을 실행하고 {@code true}를 반환한다.
     *
     * {@link #cancelWithProductLock}이 상품 락을 획득한 뒤 시작한 트랜잭션 안에서 실행한다.
     * 발송 등록은 상품 락을 사용하지 않는다. 검사 뒤 이 트랜잭션이 커밋되기 전에 발송 등록이 커밋한 변경은 검사에 반영되지 않는다.
     * 발송 기한 검사는 대상 조회와 같은 {@code now}로 변경되지 않는 {@code shipDeadlineAt}을 비교하므로, 대상 조회에 포함된 주문은 이 검사를 항상 통과한다.
     *
     * @param orderId 확인할 주문 ID
     * @param now     취소 여부 판단과 취소 시각에 사용할 현재 시각
     * @return 취소했으면 {@code true}, 조건을 만족하지 않아 건너뛰었으면 {@code false}
     * @throws BusinessException 반환 후 구매자 잔액이 저장 범위를 넘으면 {@link #cancel}이 {@code VALIDATION_ERROR}로 던진다.
     */
    private boolean cancelIfStillExpired(Long orderId, Instant now) {
        // 1. 주문 재조회. 이 트랜잭션의 영속성 컨텍스트에 엔티티를 적재하며 잠금은 걸지 않는다.
        PurchaseOrder order = purchaseOrderRepository.findById(orderId).orElse(null);
        // 2. 자동 취소 조건 재확인
        //    호출 흐름: TimeRules.isBeforeDeadline() → ShipmentRepository.existsByOrderId()
        if (order == null
                || order.getTradeStatus() != TradeStatus.IN_PROGRESS
                || order.getShippingStatus() != ShippingStatus.WAITING_SHIPMENT
                || TimeRules.isBeforeDeadline(now, order.getShipDeadlineAt())
                || shipmentRepository.existsByOrderId(orderId)) {
            return false;
        }
        // 3. 공통 취소 처리. 주문을 취소 완료로 바꾸고 상품의 남은 수량을 되돌리며 구매자에게 결제 금액 전액을 반환한다.
        //    호출 흐름: cancel() → WalletService.ensureCreditable() → PurchaseOrder.cancel() → ProductService.restoreStock() → ReservationService.reserveAgainOnCancel() → WalletService.credit()
        cancel(order, CancelledBy.SYSTEM, AUTO_CANCEL_REASON, () -> now);
        return true;
    }

    /**
     * 주문을 취소 완료(TradeStatus.CANCELLED)로 바꾸고 상품의 남은 수량을 되돌리며 구매자에게 결제 금액 전액을 반환한다.
     *
     * 당사자 취소({@link #cancelByParty})와 미발송 자동 취소({@link #cancelIfStillExpired})가 함께 사용하는 공통 처리다.
     *
     * 처리 흐름:
     *   1. 구매자 잔액에 결제 금액을 더해도 저장 범위를 넘지 않는지 확인한다. 넘으면 아무것도 바꾸지 않고 예외를 던진다.
     *   2. 주문을 취소 완료(CANCELLED)로 바꾸고 취소 주체, 사유, 종료 시각을 기록한다.
     *   3. 주문 수량만큼 상품의 남은 수량을 되돌린다. 판매 종료였으면 판매 중으로 되돌린다. 환불은 재고를 복구하지 않는다.
     *      이 주문으로 결제 종료된 예약이 있으면(합의 가격 주문) 같은 내용의 새 예약 행을 활성으로 만든다. 만료 시각은 취소 시각부터 예약 기간 뒤다.
     *   4. 구매자 잔액에 결제 금액 전액을 더하고 {@code CANCEL_REFUND} 내역을 기록한다.
     *
     * 호출하는 쪽이 상품 락을 획득한 뒤 시작한 트랜잭션 안에서 실행한다. 주문 상태 검사는 호출하는 쪽이 먼저 한다.
     * 상품의 모든 대화에 보내는 상태 이벤트는 {@link #cancelWithProductLock}이 락을 해제한 뒤에 보낸다. 복구로 다른 대화의 쓰기 가능 여부도 바뀔 수 있기 때문이다.
     *
     * @param order  취소할 주문. 호출하는 쪽 트랜잭션에서 조회한 영속 상태의 엔티티
     * @param by     취소 주체. 당사자 취소는 {@code BUYER} 또는 {@code SELLER}, 자동 취소는 {@code SYSTEM}
     * @param reason 취소 사유. 자동 취소는 {@link #AUTO_CANCEL_REASON}
     * @param nowSupplier 취소 시각을 구하는 함수. 중지 위치 2를 지난 뒤 한 번 호출하며, 구한 시각을 주문의 종료 시각과 잔액 변동 내역의 발생 시각에 사용한다.
     * @throws BusinessException     반환 후 잔액이 저장 범위를 넘으면 {@code VALIDATION_ERROR}
     * @throws IllegalStateException 주문이 진행 중·발송 대기 상태가 아니면 {@link PurchaseOrder#cancel}이 던진다.
     */
    private void cancel(PurchaseOrder order, CancelledBy by, String reason, Supplier<Instant> nowSupplier) {
        // 1. 반환 후 잔액의 저장 범위 확인. 상태를 바꾸기 전에 검사하므로 실패하면 아무것도 반영되지 않는다.
        //    호출 흐름: WalletService.ensureCreditable() → currentBalance() → AmountRules.fitsBalance()
        walletService.ensureCreditable(order.getBuyerId(), order.getPaidAmount());
        testPause.reach(PausePoint.WALLET_READ);
        // 취소 시각은 잔액 확인과 중지 위치 2를 지난 뒤, 주문 상태를 바꾸기 직전에 구한다.
        Instant now = nowSupplier.get();

        // 로깅용 - 남길 변경 전 거래 상태
        TradeStatus before = order.getTradeStatus();

        // 2. 주문을 취소 완료로 변경. 엔티티 필드만 바꾸며, UPDATE는 flush 때 dirty checking으로 실행된다.
        //    호출 흐름: PurchaseOrder.cancel() → requireState()
        order.cancel(by, reason, now);

        // 3. 주문 수량만큼 상품의 남은 수량을 되돌린다. 판매 종료였으면 판매 중으로 돌아간다. UPDATE는 flush 때 dirty checking으로 실행된다.
        //    호출 흐름: ProductService.getProduct() → ProductService.restoreStock() → Product.restoreStock()
        Product product = productService.getProduct(order.getProductId());
        // 겹침 재현 테스트의 중지 위치. 상품을 처음 조회한 직후, 남은 수량을 되돌리기 전이다. 테스트 설정이 꺼져 있거나 테스트 헤더가 없는 요청은 그대로 진행한다.
        testPause.reach(PausePoint.CANCEL_PRODUCT_READ);
        productService.restoreStock(product, order.getQuantity());
        //    합의 가격 주문이면 그 결제로 끝난 예약은 그대로 두고, 같은 상품·대화·구매 희망자·판매자·수량·제안 ID 로 새 예약 행을 만든다.
        //    호출 흐름: ReservationService.reserveAgainOnCancel() → ReservationRepository.findByFulfilledOrderIdAndStatus() → ReservationRepository.save()
        reservationService.reserveAgainOnCancel(order.getOrderId(), now);

        // 4. 구매자 잔액에 결제 금액 전액을 더하고 CANCEL_REFUND 내역을 기록한다.
        //    호출 흐름: WalletService.credit() → getOrOpen() → Wallet.apply() → Wallet.increase() → BalanceTransaction.record()
        walletService.credit(order.getBuyerId(), order.getPaidAmount(), BalanceTransactionType.CANCEL_REFUND,
                order.getOrderId(), now);
        logger.info("[주문 취소] orderId={}, memberId={}, cancelledBy={}, tradeStatus {} -> {}",
                order.getOrderId(), order.getBuyerId(), by, before, order.getTradeStatus());
    }
}

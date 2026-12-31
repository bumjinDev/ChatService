package com.chatservice.marketplace.order;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.chatservice.marketplace.order.domain.OrderEnums.ShippingStatus;
import com.chatservice.marketplace.order.domain.OrderEnums.TradeStatus;
import com.chatservice.marketplace.order.domain.PurchaseOrder;

public interface PurchaseOrderRepository extends JpaRepository<PurchaseOrder, Long> {

    /* 한 대화의 실제 당사자 주문: 상품·구매자·판매자가 모두 일치. 다른 구매자의 주문은 포함되지 않는다(BR-007, BR-008). */
    List<PurchaseOrder> findByProductIdAndBuyerIdAndSellerIdOrderByOrderIdDesc(Long productId, String buyerId, String sellerId);

    /* 구매 목록·판매 목록: 구매 확정 시각 내림차순(설계 5.2.14) */
    List<PurchaseOrder> findByBuyerIdOrderByConfirmedAtDescOrderIdDesc(String buyerId);

    List<PurchaseOrder> findBySellerIdOrderByConfirmedAtDescOrderIdDesc(String sellerId);

    /* 합의 상태 계산: 한 가격 제안으로 만든 주문 전체 */
    List<PurchaseOrder> findByOfferId(Long offerId);

    /* 합의 가격 결제의 OFFER_ALREADY_USED 검사: 한 가격 제안으로 만든 주문 가운데 거래 상태가 tradeStatus 가 아닌 주문이 있는지 */
    boolean existsByOfferIdAndTradeStatusNot(Long offerId, TradeStatus tradeStatus);

    // [주문 취소 상품 락 적용 2026-12-31] 추가: 락을 획득할 상품을 정하기 위한 조회
    /**
     * 주문의 상품 ID만 조회한다. 주문 취소가 상품 락을 획득하기 전에 어느 상품의 락을 획득할지 정할 때 사용한다.
     *
     * 주문 엔티티를 조회하지 않으므로, 락을 획득한 뒤 트랜잭션에서 조회하는 주문에 영향을 주지 않는다. 주문의 상품 ID는 주문을 만든 뒤 바뀌지 않는다.
     *
     * @param orderId 주문 ID
     * @return 주문의 상품 ID. 주문이 없으면 빈 값
     */
    @Query("select o.productId from PurchaseOrder o where o.orderId = :orderId")
    Optional<Long> findProductIdByOrderId(@Param("orderId") Long orderId);

    /**
     * 발송 기한이 지난 주문의 ID 목록을 조회한다.
     *
     * 조건: 거래 상태가 {@code tradeStatus}, 배송 상태가 {@code shippingStatus}이고 발송 기한이 {@code now} 이하인 주문.
     * 미발송 자동 취소는 {@code IN_PROGRESS}, {@code WAITING_SHIPMENT}를 전달한다.
     * 발송 정보(SHIPMENT) 행의 존재 여부는 조회 조건에 없다. 호출하는 쪽이 주문마다 다시 확인한다.
     * 엔티티가 아니라 ID만 조회하며, 잠금을 걸지 않는다. 주문 ID 오름차순으로 반환한다.
     *
     * @param tradeStatus    조회할 거래 상태
     * @param shippingStatus 조회할 배송 상태
     * @param now            기준 시각. 발송 기한이 이 값 이하인 주문을 조회한다.
     * @return 조건에 맞는 주문 ID 목록. 없으면 빈 목록
     */
    @Query("select o.orderId from PurchaseOrder o"
            + " where o.tradeStatus = :tradeStatus and o.shippingStatus = :shippingStatus and o.shipDeadlineAt <= :now"
            + " order by o.orderId")
    List<Long> findIdsByDeadlinePassed(@Param("tradeStatus") TradeStatus tradeStatus,
                                       @Param("shippingStatus") ShippingStatus shippingStatus,
                                       @Param("now") Instant now);

    /**
     * 모의 배송 완료 예정 시각이 지난 주문의 ID 목록을 조회한다.
     *
     * 조건: 거래 상태가 {@code tradeStatus}, 배송 상태가 {@code shippingStatus}이고, 배송 완료 시각이 null이며, 발송 정보의 모의 배송 완료 예정 시각이 {@code now} 이하인 주문.
     * 모의 배송 완료는 {@code IN_PROGRESS}, {@code SHIPPING}을 전달한다.
     * PURCHASE_ORDER와 SHIPMENT를 주문 ID로 내부 조인하므로, 발송 정보가 없는 주문은 조회되지 않는다.
     * 배송 완료 시각이 있는 주문을 제외하므로, 반복 실행해도 이미 기록한 배송 완료 시각과 상품 확인 기한을 다시 쓰지 않는다.
     * 엔티티가 아니라 ID만 조회하며, 잠금을 걸지 않는다. 주문 ID 오름차순으로 반환한다.
     *
     * @param tradeStatus    조회할 거래 상태
     * @param shippingStatus 조회할 배송 상태
     * @param now            기준 시각. 모의 배송 완료 예정 시각이 이 값 이하인 주문을 조회한다.
     * @return 조건에 맞는 주문 ID 목록. 없으면 빈 목록
     */
    @Query("select o.orderId from PurchaseOrder o, Shipment s"
            + " where s.orderId = o.orderId and o.shippingStatus = :shippingStatus and o.tradeStatus = :tradeStatus"
            + " and o.deliveredAt is null and s.deliveryDueAt <= :now"
            + " order by o.orderId")
    List<Long> findIdsByDeliveryDue(@Param("tradeStatus") TradeStatus tradeStatus,
                                    @Param("shippingStatus") ShippingStatus shippingStatus,
                                    @Param("now") Instant now);

    /**
     * 상품 확인 기한이 지난 주문의 ID 목록을 조회한다.
     *
     * 조건: 거래 상태가 {@code tradeStatus}, 배송 상태가 {@code shippingStatus}이고 상품 확인 기한이 {@code now} 이하인 주문.
     * 확인 기간 만료 자동 완료는 {@code IN_PROGRESS}, {@code DELIVERED}를 전달한다.
     * 기한 안에 환불 요청이 접수된 주문은 보류(ON_HOLD)이므로 거래 상태 조건에서 제외된다.
     * 환불 요청(REFUND_REQUEST) 행의 존재 여부는 조회 조건에 없다. 호출하는 쪽이 주문마다 다시 확인한다.
     * 엔티티가 아니라 ID만 조회하며, 잠금을 걸지 않는다. 주문 ID 오름차순으로 반환한다.
     *
     * @param tradeStatus    조회할 거래 상태
     * @param shippingStatus 조회할 배송 상태
     * @param now            기준 시각. 상품 확인 기한이 이 값 이하인 주문을 조회한다.
     * @return 조건에 맞는 주문 ID 목록. 없으면 빈 목록
     */
    @Query("select o.orderId from PurchaseOrder o"
            + " where o.tradeStatus = :tradeStatus and o.shippingStatus = :shippingStatus and o.inspectionDeadlineAt <= :now"
            + " order by o.orderId")
    List<Long> findIdsByInspectionExpired(@Param("tradeStatus") TradeStatus tradeStatus,
                                          @Param("shippingStatus") ShippingStatus shippingStatus,
                                          @Param("now") Instant now);
}

package com.chatservice.marketplace.conversation;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.test.util.ReflectionTestUtils;

import com.chatservice.marketplace.common.member.MemberDirectory;
import com.chatservice.marketplace.common.time.TimeRules;
import com.chatservice.marketplace.conversation.domain.Conversation;
import com.chatservice.marketplace.conversation.realtime.RealtimePublisher;
import com.chatservice.marketplace.conversation.realtime.event.ConversationStateEvent;
import com.chatservice.marketplace.conversation.service.ConversationService;
import com.chatservice.marketplace.offer.PriceOfferRepository;
import com.chatservice.marketplace.offer.service.IAgreementQueryService;
import com.chatservice.marketplace.order.PurchaseOrderRepository;
import com.chatservice.marketplace.product.domain.Product;
import com.chatservice.marketplace.product.domain.ProductCategory;
import com.chatservice.marketplace.product.service.IProductService;
import com.chatservice.marketplace.reservation.ReservationRepository;
import com.chatservice.marketplace.reservation.domain.Reservation;
import com.chatservice.marketplace.reservation.domain.ReservationStatus;
import com.chatservice.marketplace.reservation.service.ReservationQueryService;

/**
 * 상품의 모든 대화에 보내는 대화 상태 이벤트의 구매 가능 수량과 예약 조회 횟수.
 * 예약 조회는 대화 수와 관계없이 한 번만 실행되고, 대화마다 그 구매 희망자 기준 수량이 담겨야 한다.
 */
class ConversationStateAvailableQuantityTest {

    private static final long PRODUCT_ID = 1L;
    private static final Instant NOW = Instant.parse("2026-12-22T00:00:00Z");

    private final ConversationRepository conversationRepository = mock(ConversationRepository.class);
    private final ReservationRepository reservationRepository = mock(ReservationRepository.class);
    private final RealtimePublisher realtimePublisher = mock(RealtimePublisher.class);
    private final TimeRules timeRules = new TimeRules(Clock.fixed(NOW, ZoneOffset.UTC));
    private final ConversationService conversationService = new ConversationService(conversationRepository,
            mock(PriceOfferRepository.class), mock(PurchaseOrderRepository.class), mock(IProductService.class),
            new ReservationQueryService(reservationRepository, timeRules), mock(IAgreementQueryService.class),
            mock(MemberDirectory.class), realtimePublisher, timeRules);

    private Product product;

    /** 남은 수량이 10 인 판매 중 상품. */
    @BeforeEach
    void setUp() {
        product = Product.register("seller", "상품", "설명", ProductCategory.LIVING, 10_000, 10, NOW);
        ReflectionTestUtils.setField(product, "productId", PRODUCT_ID);
    }

    private Conversation conversation(long conversationId, String buyerId) {
        Conversation conversation = Conversation.open(PRODUCT_ID, buyerId, "seller", false, NOW);
        ReflectionTestUtils.setField(conversation, "conversationId", conversationId);
        return conversation;
    }

    private Reservation reservation(long conversationId, String buyerId, long quantity, Instant expiresAt) {
        return Reservation.reserve(PRODUCT_ID, conversationId, buyerId, "seller", conversationId, quantity,
                NOW.minusSeconds(600), expiresAt);
    }

    @SuppressWarnings("unchecked")
    private Map<Long, ConversationStateEvent> publishedEvents() {
        ArgumentCaptor<Map<Long, ?>> events = ArgumentCaptor.forClass(Map.class);
        verify(realtimePublisher).publishToProductConversations(eq(PRODUCT_ID), events.capture());
        return (Map<Long, ConversationStateEvent>) events.getValue();
    }

    @Test
    void 대화가_여러_개여도_예약은_한_번만_조회하고_대화마다_구매_희망자_기준_수량을_담는다() {
        when(conversationRepository.findByProductIdOrderByConversationIdAsc(PRODUCT_ID)).thenReturn(List.of(
                conversation(11, "buyerA"), conversation(12, "buyerB"), conversation(13, "buyerC"), conversation(14, "buyerD")));
        // buyerD 의 예약은 상태가 ACTIVE 이지만 만료 시각이 처리 기준 시각과 같아 만료된 예약이다
        when(reservationRepository.findByProductIdAndStatus(PRODUCT_ID, ReservationStatus.ACTIVE)).thenReturn(List.of(
                reservation(11, "buyerA", 3, NOW.plusSeconds(600)),
                reservation(12, "buyerB", 2, NOW.plusSeconds(600)),
                reservation(14, "buyerD", 1, NOW)));

        conversationService.publishStateToProductConversations(product);

        Map<Long, ConversationStateEvent> events = publishedEvents();
        assertThat(events.keySet()).containsExactly(11L, 12L, 13L, 14L);
        assertThat(events.get(11L).availableQuantity()).as("본인 예약 3개는 빼지 않는다").isEqualTo(8);
        assertThat(events.get(12L).availableQuantity()).as("본인 예약 2개는 빼지 않는다").isEqualTo(7);
        assertThat(events.get(13L).availableQuantity()).as("예약이 없으면 만료 전 예약을 모두 뺀다").isEqualTo(5);
        assertThat(events.get(14L).availableQuantity()).as("만료된 예약은 빼지 않는다").isEqualTo(5);
        assertThat(events.values()).allSatisfy(event -> assertThat(event.remainingQuantity()).isEqualTo(10));
        verify(reservationRepository, times(1)).findByProductIdAndStatus(PRODUCT_ID, ReservationStatus.ACTIVE);
    }

    @Test
    void 예약_수량_합계가_남은_수량보다_많으면_음수를_그대로_담는다() {
        when(conversationRepository.findByProductIdOrderByConversationIdAsc(PRODUCT_ID)).thenReturn(List.of(
                conversation(11, "buyerA"), conversation(12, "buyerB")));
        when(reservationRepository.findByProductIdAndStatus(PRODUCT_ID, ReservationStatus.ACTIVE)).thenReturn(List.of(
                reservation(11, "buyerA", 12, NOW.plusSeconds(600))));

        conversationService.publishStateToProductConversations(product);

        Map<Long, ConversationStateEvent> events = publishedEvents();
        assertThat(events.get(11L).availableQuantity()).isEqualTo(10);
        assertThat(events.get(12L).availableQuantity()).isEqualTo(-2);
    }

    @Test
    void 대화가_없으면_예약을_조회하지_않고_빈_이벤트_목록을_넘긴다() {
        when(conversationRepository.findByProductIdOrderByConversationIdAsc(PRODUCT_ID)).thenReturn(List.of());

        conversationService.publishStateToProductConversations(product);

        assertThat(publishedEvents()).isEmpty();
        verify(reservationRepository, never()).findByProductIdAndStatus(any(), any());
    }
}

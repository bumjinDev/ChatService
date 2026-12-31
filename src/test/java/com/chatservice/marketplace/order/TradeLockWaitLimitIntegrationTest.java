package com.chatservice.marketplace.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;

import com.chatservice.marketplace.product.lock.ProductLock;
import com.chatservice.marketplace.product.lock.ProductLockRegistry;
import com.chatservice.marketplace.support.IntegrationTestSupport;
import com.chatservice.marketplace.support.TestMember;
import com.chatservice.marketplace.testsupport.TradeTestLogFilter;
import com.fasterxml.jackson.databind.JsonNode;

/**
 * 결제와 가격 제안 수락이 락을 기다리는 최대 시간(설정 {@code marketplace.product-lock.max-wait-ms}) 검증.
 *
 * 다른 스레드가 상품의 락을 보유한 동안 요청을 보내 최대 대기 시간이 지났을 때의 응답과 데이터를 확인한다.
 * 테스트 시간을 줄이려고 최대 대기 시간을 300 ms로 지정한다. 주문 취소에는 최대 대기 시간을 적용하지 않는다.
 */
@ExtendWith(OutputCaptureExtension.class)
@TestPropertySource(properties = {
        "marketplace.product-lock.fair=true",
        "marketplace.product-lock.max-wait-ms=300"})
@Import(TradeLockWaitLimitIntegrationTest.TestLogConfig.class)
class TradeLockWaitLimitIntegrationTest extends IntegrationTestSupport {

    private static final long MAX_WAIT_MILLIS = 300;

    /** 테스트 로그를 기록하는 필터만 등록한다. 테스트 설정 전체를 켜면 시계가 둘이 되어 통합 테스트의 시계와 겹친다. */
    @TestConfiguration
    static class TestLogConfig {
        @Bean
        TradeTestLogFilter tradeTestLogFilter() {
            return new TradeTestLogFilter();
        }
    }

    @Autowired
    private ProductLockRegistry productLockRegistry;

    /** 다른 스레드가 상품의 락을 보유하게 한다. {@code close()}를 호출하면 락을 해제한다. */
    private final class LockHolder implements AutoCloseable {
        private final CountDownLatch release = new CountDownLatch(1);
        private final Thread thread;

        LockHolder(long productId) throws InterruptedException {
            ProductLock lock = productLockRegistry.lockOf(productId);
            CountDownLatch held = new CountDownLatch(1);
            thread = new Thread(() -> {
                lock.lock();
                try {
                    held.countDown();
                    release.await(10, TimeUnit.SECONDS);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    lock.unlock();
                }
            }, "lock-holder");
            thread.start();
            assertThat(held.await(5, TimeUnit.SECONDS)).isTrue();
        }

        void releaseAfter(long millis) {
            CompletableFuture.delayedExecutor(millis, TimeUnit.MILLISECONDS).execute(release::countDown);
        }

        @Override
        public void close() throws InterruptedException {
            release.countDown();
            thread.join(5_000);
        }
    }

    private static List<String> stagesOf(CapturedOutput output, String requestId) {
        Matcher matcher = Pattern.compile("요청ID=" + requestId + " 단계=(\\S+)").matcher(output.getAll());
        return matcher.results().map(result -> result.group(1)).toList();
    }

    private JsonNode placeOrderWithTestLog(TestMember buyer, long productId, long quantity, String requestId, int expectedStatus)
            throws Exception {
        return objectMapper.readTree(mockMvc.perform(post("/api/orders")
                        .contentType(MediaType.APPLICATION_JSON)
                        .cookie(buyer.cookie())
                        .header("X-Test-Log-Name", URLEncoder.encode("락 대기 시간 제한 통합 테스트", StandardCharsets.UTF_8))
                        .header("X-Test-Log-Run-Id", "itest-run")
                        .header("X-Test-Log-Request-Id", requestId)
                        .content(objectMapper.writeValueAsString(orderBody(productId, quantity, null))))
                .andExpect(status().is(expectedStatus))
                .andReturn().getResponse().getContentAsString(StandardCharsets.UTF_8));
    }

    @Test
    void 최대_대기_시간_동안_락을_얻지_못한_결제는_409_TRADE_WAIT_TIMEOUT이고_데이터를_바꾸지_않으며_다시_결제할_수_있다(CapturedOutput output)
            throws Exception {
        TestMember seller = member("seller");
        TestMember buyer = member("buyer");
        long productId = registerProduct(seller, 10_000, 5);
        charge(buyer, 50_000);

        try (LockHolder holder = new LockHolder(productId)) {
            long startedAt = System.nanoTime();
            JsonNode error = placeOrderWithTestLog(buyer, productId, 2, "pay-timeout", 409);
            long elapsedMillis = (System.nanoTime() - startedAt) / 1_000_000;

            assertThat(error.get("code").asText()).isEqualTo("TRADE_WAIT_TIMEOUT");
            assertThat(error.get("message").asText()).isEqualTo("요청이 많아 지금 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.");
            assertThat(elapsedMillis).isBetween(MAX_WAIT_MILLIS, 5_000L);
            // 락을 얻지 못한 요청이 다른 요청의 락을 해제하지 않는다
            assertThat(productLockRegistry.lockOf(productId).isLocked()).isTrue();
            assertThat(productLockRegistry.lockOf(productId).ownerName()).isEqualTo("lock-holder");
        }
        assertThat(balanceOf(buyer)).isEqualTo(50_000);
        assertThat(transactionCount(buyer, "PURCHASE")).isZero();
        assertThat(remainingQuantity(productId)).isEqualTo(5);
        assertThat(orderCount(productId)).isZero();

        // 시간 초과로 끝난 요청은 락 획득 이후의 로그를 기록하지 않고 락대기시간초과로그를 한 번 기록한다
        assertThat(stagesOf(output, "pay-timeout"))
                .containsExactly("요청수신", "락요청상태로그", "요청시대기열로그", "락대기시간초과로그", "요청응답");
        assertThat(output.getAll()).containsPattern("요청ID=pay-timeout 단계=락대기시간초과로그 \\| 상품ID=" + productId
                + " 구매자ID=" + buyer.id() + " 요청수량=2 잠금모드=공정 제한시간ms=300 기다린시간ms=\\d+ 보유스레드=lock-holder 대기수=0");

        placeOrder(buyer, productId, 2, null);
        assertThat(remainingQuantity(productId)).isEqualTo(3);
        assertThat(balanceOf(buyer)).isEqualTo(30_000);
    }

    @Test
    void 최대_대기_시간_안에_락을_얻은_결제는_성공하고_기존_로그의_단계와_순서가_그대로다(CapturedOutput output) throws Exception {
        TestMember seller = member("seller");
        TestMember buyer = member("buyer");
        long productId = registerProduct(seller, 10_000, 5);
        charge(buyer, 50_000);

        try (LockHolder holder = new LockHolder(productId)) {
            holder.releaseAfter(50);
            assertThat(placeOrderWithTestLog(buyer, productId, 2, "pay-ok", 201).get("quantity").asLong()).isEqualTo(2);
        }
        assertThat(remainingQuantity(productId)).isEqualTo(3);
        assertThat(stagesOf(output, "pay-ok")).containsExactly("요청수신", "락요청상태로그", "요청시대기열로그", "락획득상태로그",
                "획득시대기열로그", "결제시작", "남은수량판단", "구매가능수량판단", "잔액판단", "주문저장처리완료", "차감처리완료", "커밋전",
                "커밋완료", "락해제상태로그", "해제시대기열로그", "요청응답");
    }

    @Test
    void 최대_대기_시간_동안_락을_얻지_못한_수락은_409_TRADE_WAIT_TIMEOUT이고_같은_제안을_다시_수락할_수_있다() throws Exception {
        TestMember seller = member("seller");
        TestMember buyer = member("buyer");
        long productId = registerProduct(seller, 10_000, 5);
        long offerId = propose(buyer, startConversation(buyer, productId), 9_000, 3);

        try (LockHolder holder = new LockHolder(productId)) {
            JsonNode error = json(postJson("/api/offers/" + offerId + "/accept", seller, null).andExpect(status().isConflict()));
            assertThat(error.get("code").asText()).isEqualTo("TRADE_WAIT_TIMEOUT");
        }
        assertThat(offerStatus(offerId)).isEqualTo("PENDING");
        assertThat(count("SELECT COUNT(*) FROM RESERVATION WHERE PRODUCT_ID = ?", productId)).isZero();

        respond(seller, offerId, true);
        assertThat(offerStatus(offerId)).isEqualTo("ACCEPTED");
    }

    @Test
    void 제안_거절은_상품의_락을_기다리지_않는다() throws Exception {
        TestMember seller = member("seller");
        TestMember buyer = member("buyer");
        long productId = registerProduct(seller, 10_000, 5);
        long offerId = propose(buyer, startConversation(buyer, productId), 9_000, 3);

        try (LockHolder holder = new LockHolder(productId)) {
            respond(seller, offerId, false);
        }
        assertThat(offerStatus(offerId)).isEqualTo("REJECTED");
    }

    @Test
    void 주문_취소는_최대_대기_시간이_지나도_계속_기다렸다가_처리된다() throws Exception {
        TestMember seller = member("seller");
        TestMember buyer = member("buyer");
        long productId = registerProduct(seller, 10_000, 5);
        charge(buyer, 50_000);
        long orderId = placeOrder(buyer, productId, 5, null).get("orderId").asLong();

        try (LockHolder holder = new LockHolder(productId)) {
            holder.releaseAfter(MAX_WAIT_MILLIS * 3);
            long startedAt = System.nanoTime();
            JsonNode cancelled = json(postJson("/api/orders/" + orderId + "/cancel", buyer, Map.of("reason", "변심"))
                    .andExpect(status().isOk()));
            assertThat((System.nanoTime() - startedAt) / 1_000_000).isGreaterThan(MAX_WAIT_MILLIS * 2);
            assertThat(cancelled.get("tradeStatus").asText()).isEqualTo("CANCELLED");
        }
        assertThat(remainingQuantity(productId)).isEqualTo(5);
        assertThat(balanceOf(buyer)).isEqualTo(50_000);
    }
}

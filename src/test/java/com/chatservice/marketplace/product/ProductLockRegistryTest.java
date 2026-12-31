package com.chatservice.marketplace.product;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;

import com.chatservice.marketplace.product.lock.ProductLock;
import com.chatservice.marketplace.product.lock.ProductLockRegistry;

/** 상품 락의 최대 대기 시간 설정 검증. 서버와 DB를 사용하지 않는다. */
class ProductLockRegistryTest {

    /** 다른 스레드가 holdMillis 동안 락을 보유한 상태에서 락 획득을 요청하고, 획득 여부와 기다린 시간을 돌려준다. */
    private static long[] acquireWhileHeld(ProductLockRegistry registry, long holdMillis) throws Exception {
        ProductLock lock = registry.lockOf(1L);
        CountDownLatch held = new CountDownLatch(1);
        CompletableFuture<Void> holder = CompletableFuture.runAsync(() -> {
            lock.lock();
            try {
                held.countDown();
                TimeUnit.MILLISECONDS.sleep(holdMillis);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } finally {
                lock.unlock();
            }
        });
        held.await();
        long startedAt = System.nanoTime();
        boolean acquired = registry.acquireForTrade(lock);
        long waitedMillis = (System.nanoTime() - startedAt) / 1_000_000;
        assertThat(lock.isHeldByCurrentThread()).isEqualTo(acquired);
        if (acquired) {
            lock.unlock();
        }
        holder.get(5, TimeUnit.SECONDS);
        return new long[] {acquired ? 1 : 0, waitedMillis};
    }

    @Test
    void 최대_대기_시간이_0이면_락이_해제될_때까지_기다린다() throws Exception {
        long[] result = acquireWhileHeld(new ProductLockRegistry(true, 0), 700);
        assertThat(result[0]).isEqualTo(1);
        assertThat(result[1]).isGreaterThan(600);
    }

    @Test
    void 최대_대기_시간이_지나면_락을_얻지_못하고_끝난다() throws Exception {
        long[] result = acquireWhileHeld(new ProductLockRegistry(true, 200), 700);
        assertThat(result[0]).isZero();
        assertThat(result[1]).isBetween(195L, 600L);
    }

    @Test
    void 최대_대기_시간에_음수를_지정하면_서버를_시작하지_않는다() {
        assertThatThrownBy(() -> new ProductLockRegistry(true, -1)).isInstanceOf(IllegalArgumentException.class);
    }
}

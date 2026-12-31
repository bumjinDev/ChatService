package com.chatservice.marketplace.product.lock;

import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * 상품마다 {@link ProductLock} 잠금 객체를 하나씩 보관한다.
 *
 * 가격 제안 수락과 결제는 같은 상품의 요청을 한 건씩 실행하려고, 이 클래스가 돌려준 잠금 객체를 {@link #acquireForTrade}에 전달해 락을 획득하고
 * 커밋이나 롤백이 끝난 뒤 {@code unlock()}을 호출해 락을 해제한다. 같은 잠금 객체를 사용하는 요청끼리만 서로 기다리므로,
 * 상품 ID 의 숫자가 같으면 언제나 같은 잠금 객체를 돌려주는 이 맵을 둔다.
 *
 * 잠금 객체의 공정·비공정 모드는 설정 {@code marketplace.product-lock.fair}로 정하며 기본값은 {@code false}(비공정)다.
 * 이 클래스가 만드는 모든 잠금 객체에 같은 모드를 적용한다. 서버를 시작할 때 정하며, 실행 중에는 바꾸지 않는다.
 *
 * [최대 대기 시간 적용 2026-12-31] 추가
 * 가격 제안 수락과 결제가 락을 기다리는 최대 시간은 설정 {@code marketplace.product-lock.max-wait-ms}로 정한다. 기본값 0은 제한 없이 기다린다는 뜻이다.
 * 주문 취소는 이 설정을 적용하지 않고 잠금 객체의 {@code lock()}을 직접 호출한다.
 *
 * 맵에 넣은 잠금 객체는 지우지 않는다. 락을 기다리는 요청이 있는데 그 상품의 잠금 객체를 지우면, 다음 요청이 새 객체를 받아
 * 기다리던 요청과 서로 기다리지 않게 된다. 서버가 실행되는 동안 수락이나 결제가 들어온 상품 수만큼 잠금 객체가 남고, 서버를 다시 시작하면 비워진다.
 *
 * 1~6차 잠금 모드 비교 테스트에 사용하는 접수순번과 획득순번도 상품마다 보관한다. 두 순번은 각각 상품마다 1부터 1씩 증가하며,
 * 같은 상품의 가격 제안 수락 요청과 결제 요청에 번호를 이어서 부여한다. 서버가 실행되는 동안에는 초기화하지 않는다.
 */
@Component
public class ProductLockRegistry {

    private static final Logger logger = LoggerFactory.getLogger(ProductLockRegistry.class);

    // 상품 ID → 그 상품의 잠금 객체. 여러 요청 스레드가 동시에 찾고 넣으므로 ConcurrentHashMap 을 쓴다
    private final ConcurrentHashMap<Long, ProductLock> locks = new ConcurrentHashMap<>();
    // 상품 ID → 그 상품에 마지막으로 부여한 접수순번
    private final ConcurrentHashMap<Long, AtomicLong> receivedSequences = new ConcurrentHashMap<>();
    // 상품 ID → 그 상품에 마지막으로 부여한 획득순번
    private final ConcurrentHashMap<Long, AtomicLong> acquiredSequences = new ConcurrentHashMap<>();
    // 잠금 객체를 만들 때 적용하는 모드. true 이면 공정 모드, false 이면 비공정 모드다
    private final boolean fair;
    // [최대 대기 시간 적용 2026-12-31] 추가: 결제와 가격 제안 수락이 락을 기다리는 최대 시간(ms). 0이면 제한 없이 기다린다
    private final long maxWaitMillis;

    // [최대 대기 시간 적용 2026-12-31] 변경: 최대 대기 시간을 설정에서 읽고, 서버에 적용된 두 설정을 시작할 때 한 번 기록한다
    public ProductLockRegistry(@Value("${marketplace.product-lock.fair:false}") boolean fair,
                               @Value("${marketplace.product-lock.max-wait-ms:0}") long maxWaitMillis) {
        if (maxWaitMillis < 0) {
            throw new IllegalArgumentException("marketplace.product-lock.max-wait-ms는 0 이상이어야 한다: " + maxWaitMillis);
        }
        this.fair = fair;
        this.maxWaitMillis = maxWaitMillis;
        logger.info("[상품 락 설정] 잠금모드={}, 최대대기시간ms={}", fair ? "공정" : "비공정",
                maxWaitMillis == 0 ? "제한없음" : maxWaitMillis);
    }

    /**
     * 상품의 잠금 객체를 돌려준다. 같은 상품 ID 로 호출하면 언제나 같은 객체를 돌려준다.
     *
     * 상품 ID 가 맵에 없으면 설정한 모드로 새 잠금 객체를 만들어 보관한 뒤 돌려준다. 「없으면 만들어 넣는다」를 한 동작으로 실행하므로,
     * 같은 상품의 첫 요청 두 건이 동시에 호출해도 잠금 객체는 하나만 만들어지고 두 요청이 같은 객체를 받는다.
     *
     * @param productId 상품 ID
     * @return 그 상품의 잠금 객체. {@code lock()}으로 락을 획득하고 {@code finally} 블록에서 {@code unlock()}으로 해제한다
     */
    public ProductLock lockOf(Long productId) {
        return locks.computeIfAbsent(productId, id -> new ProductLock(fair));
    }

    // [최대 대기 시간 적용 2026-12-31] 추가
    /**
     * 결제나 가격 제안 수락이 사용할 락을 획득한다. 다른 요청이 락을 보유하고 있으면 설정한 최대 대기 시간까지만 기다린다.
     *
     * 시간을 지정한 {@code tryLock}은 공정 모드의 순서를 지킨다. 먼저 기다리는 요청이 있으면 락이 비어 있어도 먼저 획득하지 않는다.
     * 최대 대기 시간이 0이면 {@code lock()}으로 제한 없이 기다린다.
     *
     * @param lock 상품의 잠금 객체
     * @return 락을 획득했으면 {@code true}. {@code true}일 때만 호출하는 쪽이 {@code unlock()}으로 해제한다.
     *         최대 대기 시간이 지났거나 서버 종료로 대기가 중단되어 락을 획득하지 못했으면 {@code false}
     */
    public boolean acquireForTrade(ProductLock lock) {
        if (maxWaitMillis == 0) {
            lock.lock();
            return true;
        }
        try {
            return lock.tryLock(maxWaitMillis, TimeUnit.MILLISECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
    }

    /** 결제와 가격 제안 수락이 락을 기다리는 최대 시간(ms). 0이면 제한 없이 기다린다. */
    public long maxWaitMillis() {
        return maxWaitMillis;
    }

    /**
     * 상품의 다음 접수순번을 부여한다. 락을 호출하기 전에 호출한다.
     *
     * @param productId 상품 ID
     * @return 그 상품에 부여한 접수순번. 첫 번호는 1이다
     */
    public long nextReceivedSequence(Long productId) {
        return receivedSequences.computeIfAbsent(productId, id -> new AtomicLong()).incrementAndGet();
    }

    /**
     * 상품의 다음 획득순번을 부여한다. 락을 획득한 직후, 락을 보유한 상태에서 호출하므로 번호의 순서가 실제 락 획득 순서와 같다.
     *
     * @param productId 상품 ID
     * @return 그 상품에 부여한 획득순번. 첫 번호는 1이다
     */
    public long nextAcquiredSequence(Long productId) {
        return acquiredSequences.computeIfAbsent(productId, id -> new AtomicLong()).incrementAndGet();
    }
}

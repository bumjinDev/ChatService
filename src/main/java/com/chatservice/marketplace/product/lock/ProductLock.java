package com.chatservice.marketplace.product.lock;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.locks.ReentrantLock;

/**
 * 현재 락을 보유한 스레드와 대기열을 조회할 수 있는 상품별 잠금 객체.
 *
 * 나중에 도착한 요청이 먼저 기다리던 요청보다 먼저 락을 획득했는지 확인하려면 락을 해제하기 직전의 대기열이 필요하다.
 * {@link ReentrantLock}의 조회 메서드는 {@code protected}라서 결제와 가격 제안 수락 코드에서 직접 호출할 수 없으므로,
 * 이 클래스가 조회 결과를 {@code public} 메서드로 반환한다.
 *
 * {@code lock()}과 {@code unlock()}은 재정의하지 않는다. 락을 획득하고 해제하는 동작은 {@link ReentrantLock}과 같다.
 */
public class ProductLock extends ReentrantLock {

    private static final long serialVersionUID = 1L;

    /**
     * @param fair {@code true}이면 공정 모드, {@code false}이면 비공정 모드
     */
    public ProductLock(boolean fair) {
        super(fair);
    }

    /**
     * 현재 락을 보유한 스레드의 이름을 조회한다.
     *
     * 락을 보유하지 않은 스레드가 호출하면 조회한 직후에 보유 스레드가 바뀔 수 있다.
     *
     * @return 보유 스레드의 이름. 락이 비어 있으면 {@code -}
     */
    public String ownerName() {
        Thread owner = getOwner();
        return owner == null ? "-" : owner.getName();
    }

    /**
     * 락을 기다리는 스레드를 대기열에 들어간 순서대로 조회한다. 첫 번째 스레드가 가장 먼저 들어간 스레드다.
     *
     * 락을 보유한 상태에서 호출하면, 반환된 스레드는 모두 락을 기다리고 있는 스레드다.
     * Java 명세는 {@code getQueuedThreads()}가 반환하는 순서를 보장하지 않는다. JDK 21 의 구현은 마지막에 들어간 스레드부터
     * 반환하므로 순서를 뒤집는다. JDK 를 바꾸면 반환 순서를 다시 확인해야 한다.
     *
     * @return 락을 기다리는 스레드. 없으면 빈 목록
     */
    public List<Thread> waitingThreads() {
        List<Thread> waiting = new ArrayList<>(getQueuedThreads());
        Collections.reverse(waiting);
        return waiting;
    }
}

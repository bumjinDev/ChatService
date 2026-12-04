package com.chatservice.marketplace.testsupport;

import java.sql.SQLException;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

import javax.sql.DataSource;

import org.apache.tomcat.util.threads.ThreadPoolExecutor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.boot.web.context.WebServerApplicationContext;
import org.springframework.boot.web.embedded.tomcat.TomcatWebServer;
import org.springframework.boot.web.server.WebServer;
import org.springframework.context.ApplicationContext;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

import com.github.gavlyukovskiy.boot.jdbc.decorator.DecoratedDataSource;
import com.zaxxer.hikari.HikariDataSource;
import com.zaxxer.hikari.HikariPoolMXBean;

import jakarta.annotation.PreDestroy;

/**
 * 서버의 요청 처리 스레드 풀과 DB 커넥션 풀의 상태를 1초 간격으로 공통 로그 형식으로 기록한다.
 *
 * 부하 측정에서 요청이 스레드 풀이나 커넥션 풀에서 대기하기 시작하는 시점을 서버 로그로 확인하는 데 사용한다.
 * 기록하는 값은 조회한 순간의 값이다. 1초 사이에 발생했다가 사라진 최댓값은 기록되지 않을 수 있다.
 *
 * - 테스트 설정({@code marketplace.test-support.enabled})이 켜져 있을 때만 등록된다.
 * - 테스트 요청({@link TradeTestLogFilter}가 다루는 요청)을 마지막으로 수신한 뒤 {@value #KEEP_LOGGING_SECONDS}초 동안만 기록한다.
 *   테스트 요청이 들어오지 않는 시간에는 아무것도 기록하지 않는다.
 * - 요청 하나에 속한 로그가 아니므로 요청 ID 는 {@code -}이고, 테스트명과 실행 ID 는 가장 최근에 수신한 테스트 요청의 값이다.
 * - 스레드 풀과 커넥션 풀의 값을 조회만 하고 바꾸지 않는다. 업무 처리의 값과 순서는 바꾸지 않는다.
 * - 스케줄러 스레드({@code scheduling-1})는 다른 주기 작업과 공유되므로, 1초 간격이 다른 작업의 실행 시간에 영향받지 않도록 전용 스레드 하나로 실행한다.
 */
@Component
@ConditionalOnProperty(name = "marketplace.test-support.enabled", havingValue = "true")
public class ServerResourceUsageLog {

    private static final Logger logger = LoggerFactory.getLogger(ServerResourceUsageLog.class);

    private static final String FEATURE = "서버 자원 사용량";
    private static final String FILE = "ServerResourceUsageLog.java";
    private static final String METHOD = "logUsage";
    private static final String STAGE = "자원사용량";
    private static final String NONE = "-";

    // 기록 간격
    private static final long LOG_PERIOD_MILLIS = 1_000;
    // 테스트 요청을 마지막으로 수신한 뒤 기록을 계속하는 시간. 부하를 멈춘 뒤 서버가 회복하는 구간(60초 관측)을 포함하도록 120초로 둔다
    private static final long KEEP_LOGGING_SECONDS = 120;
    private static final long KEEP_LOGGING_NANOS = TimeUnit.SECONDS.toNanos(KEEP_LOGGING_SECONDS);

    private final ApplicationContext applicationContext;
    private final DataSource dataSource;

    // 내장 웹 서버(Tomcat)의 요청 처리 스레드 풀. 서버가 시작된 뒤에 찾는다. 찾지 못하면 null 이고 스레드 항목은 「-」로 기록한다
    private volatile ThreadPoolExecutor requestThreadPool;
    // DB 커넥션 풀(HikariCP). 찾지 못하면 null 이고 커넥션 항목은 「-」로 기록한다
    private volatile HikariDataSource connectionPool;
    private volatile ScheduledExecutorService scheduler;

    public ServerResourceUsageLog(ApplicationContext applicationContext, DataSource dataSource) {
        this.applicationContext = applicationContext;
        this.dataSource = dataSource;
    }

    /**
     * 서버가 요청을 받을 준비를 마친 뒤 스레드 풀과 커넥션 풀을 찾고, 전용 스레드로 1초 간격의 기록을 시작한다.
     * 내장 웹 서버는 애플리케이션 컨텍스트가 모두 준비된 뒤에야 조회할 수 있으므로 생성자가 아니라 이 시점에 찾는다.
     */
    @EventListener(ApplicationReadyEvent.class)
    public synchronized void start() {
        if (scheduler != null) {
            return;
        }
        requestThreadPool = findRequestThreadPool();
        connectionPool = findConnectionPool();
        logger.info("[서버 자원 사용량] 1초 간격 기록 준비. 요청 처리 스레드 풀={}, DB 커넥션 풀={}",
                requestThreadPool == null ? "찾지 못함" : "찾음", connectionPool == null ? "찾지 못함" : "찾음");
        ScheduledExecutorService created = Executors.newSingleThreadScheduledExecutor(runnable -> {
            Thread thread = new Thread(runnable, "server-resource-usage-log");
            // 서버 종료를 이 스레드가 막지 않게 한다
            thread.setDaemon(true);
            return thread;
        });
        created.scheduleAtFixedRate(this::logUsage, LOG_PERIOD_MILLIS, LOG_PERIOD_MILLIS, TimeUnit.MILLISECONDS);
        scheduler = created;
    }

    @PreDestroy
    public synchronized void stop() {
        if (scheduler != null) {
            scheduler.shutdownNow();
            scheduler = null;
        }
    }

    /**
     * 스레드 풀과 커넥션 풀의 지금 값을 한 줄로 기록한다. 전용 스레드가 1초마다 호출한다.
     *
     * 예외가 이 메서드 밖으로 나가면 이후의 주기 실행이 모두 취소되므로, 조회나 기록 중의 예외는 경고 로그만 기록하고 다음 주기에 다시 실행한다.
     */
    private void logUsage() {
        try {
            TradeTestLog.LastTestRequest last = TradeTestLog.lastTestRequest();
            // 테스트 요청을 수신한 적이 없거나, 마지막 수신 뒤 정해진 시간이 지났으면 기록하지 않는다
            if (last == null || System.nanoTime() - last.receivedNanos() > KEEP_LOGGING_NANOS) {
                return;
            }

            Object maxThreads = NONE;
            Object currentThreads = NONE;
            Object busyThreads = NONE;
            ThreadPoolExecutor threadPool = requestThreadPool;
            if (threadPool != null) {
                maxThreads = threadPool.getMaximumPoolSize();   // 스레드 풀이 생성할 수 있는 최대 스레드 수
                currentThreads = threadPool.getPoolSize();      // 지금 생성되어 있는 스레드 수
                busyThreads = threadPool.getActiveCount();      // 요청을 처리 중인 스레드 수
            }

            Object totalConnections = NONE;
            Object activeConnections = NONE;
            Object idleConnections = NONE;
            Object threadsAwaitingConnection = NONE;
            HikariDataSource hikari = connectionPool;
            // 커넥션 풀은 첫 커넥션을 요청받을 때 만들어진다. 그 전에는 null 이다
            HikariPoolMXBean pool = (hikari == null) ? null : hikari.getHikariPoolMXBean();
            if (pool != null) {
                totalConnections = pool.getTotalConnections();                     // 풀이 보유한 커넥션 수
                activeConnections = pool.getActiveConnections();                   // 요청이 획득해 사용 중인 커넥션 수
                idleConnections = pool.getIdleConnections();                       // 풀에서 대기 중인 유휴 커넥션 수
                threadsAwaitingConnection = pool.getThreadsAwaitingConnection();   // 커넥션 획득 대기 스레드 수
            }

            TradeTestLog.eventOutsideRequest(logger, last.testName(), last.runId(), FEATURE, FILE, METHOD, STAGE,
                    "작업스레드최대", maxThreads, "작업스레드현재", currentThreads, "작업스레드사용중", busyThreads,
                    "커넥션전체", totalConnections, "커넥션사용중", activeConnections, "커넥션유휴", idleConnections,
                    "커넥션대기스레드", threadsAwaitingConnection);
        } catch (RuntimeException e) {
            logger.warn("[서버 자원 사용량] 조회 또는 기록 실패: {}", e.toString());
        }
    }

    /** 내장 웹 서버(Tomcat)의 요청 처리 스레드 풀을 찾는다. 내장 Tomcat 이 아니거나 스레드 풀의 종류가 다르면 {@code null}. */
    private ThreadPoolExecutor findRequestThreadPool() {
        if (!(applicationContext instanceof WebServerApplicationContext webServerContext)) {
            return null;
        }
        WebServer webServer = webServerContext.getWebServer();
        if (!(webServer instanceof TomcatWebServer tomcatWebServer)) {
            return null;
        }
        Executor executor = tomcatWebServer.getTomcat().getConnector().getProtocolHandler().getExecutor();
        return (executor instanceof ThreadPoolExecutor threadPool) ? threadPool : null;
    }

    /**
     * DB 커넥션 풀(HikariCP)을 찾는다. SQL 기록(p6spy)을 위해 DataSource 가 한 번 감싸져 있으므로 감싸기 전의 DataSource 를 먼저 꺼낸다.
     * HikariCP 가 아니면 {@code null}.
     */
    private HikariDataSource findConnectionPool() {
        DataSource real = (dataSource instanceof DecoratedDataSource decorated) ? decorated.getRealDataSource() : dataSource;
        if (real instanceof HikariDataSource hikari) {
            return hikari;
        }
        try {
            return real.isWrapperFor(HikariDataSource.class) ? real.unwrap(HikariDataSource.class) : null;
        } catch (SQLException e) {
            return null;
        }
    }
}

select to_char(systimestamp at time zone '+09:00','YYYY-MM-DD"T"HH24:MI:SS.FF3TZH:TZM'), event, wait_class, total_waits, time_waited_micro from v$system_event where wait_class <> 'Idle';

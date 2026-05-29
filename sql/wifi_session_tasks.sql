-- ----------------------------------------------------------------------------
-- 1. Все пользователи, которые за последние 3 месяца использовали станции
--    50 или 161 более 50 раз.
-- ----------------------------------------------------------------------------
WITH station_usage AS (
    SELECT uid, start_station AS station, start_dttm AS event_dttm
    FROM wifi_session
    UNION ALL
    SELECT uid, stop_station AS station, stop_dttm AS event_dttm
    FROM wifi_session
)
SELECT uid,
       COUNT(*) AS usage_cnt
FROM station_usage
WHERE station IN (50, 161)
  AND event_dttm >= CURRENT_DATE - INTERVAL '3 months'
GROUP BY uid
HAVING COUNT(*) > 50
ORDER BY usage_cnt DESC;


-- ----------------------------------------------------------------------------
-- 2. Все сессии, которые начинаются раньше, чем закончилась предшествующая
--    сессия (в рамках каждого пользователя) — т.е. пересекающиеся сессии.
-- ----------------------------------------------------------------------------
WITH ordered AS (
    SELECT uid,
           start_dttm,
           stop_dttm,
           start_station,
           stop_station,
           MAX(stop_dttm) OVER (
               PARTITION BY uid
               ORDER BY start_dttm, stop_dttm
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS prev_max_stop_dttm
    FROM wifi_session
)
SELECT uid,
       start_dttm,
       stop_dttm,
       start_station,
       stop_station
FROM ordered
WHERE prev_max_stop_dttm IS NOT NULL
  AND start_dttm < prev_max_stop_dttm
ORDER BY uid, start_dttm;


-- ----------------------------------------------------------------------------
-- 3. ТОП-10 самых посещаемых станций.
-- ----------------------------------------------------------------------------
WITH station_visits AS (
    SELECT start_station AS station FROM wifi_session
    UNION ALL
    SELECT stop_station AS station FROM wifi_session
)
SELECT station,
       COUNT(*) AS visits
FROM station_visits
GROUP BY station
ORDER BY visits DESC, station
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 4. Для каждого пользователя — станция, на которой он чаще всего заканчивает
--    свой день.
-- ----------------------------------------------------------------------------
WITH day_last AS (
    SELECT uid,
           CAST(start_dttm AS DATE) AS day_dt,
           stop_station,
           ROW_NUMBER() OVER (
               PARTITION BY uid, CAST(start_dttm AS DATE)
               ORDER BY stop_dttm DESC, start_dttm DESC
           ) AS rn
    FROM wifi_session
),
ranked AS (
    SELECT uid,
           stop_station,
           COUNT(*) AS days_cnt,
           ROW_NUMBER() OVER (
               PARTITION BY uid
               ORDER BY COUNT(*) DESC, stop_station
           ) AS rn
    FROM day_last
    WHERE rn = 1
    GROUP BY uid, stop_station
)
SELECT uid,
       stop_station AS most_frequent_end_station,
       days_cnt
FROM ranked
WHERE rn = 1
ORDER BY uid;
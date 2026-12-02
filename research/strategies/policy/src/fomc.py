# FOMC announcement calendar 2009 to 2026, typed from the Federal Reserve's public pages (collected 2026-12-02).
# Scheduled meetings, decision (second) day, from:
#   https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm            (2021 to 2026)
#   https://www.federalreserve.gov/monetarypolicy/fomchistorical2009.htm       (one page per year, 2009 to 2020)
# Statement release times (New York): 2:15 p.m. until January 2013; 12:30 p.m. on the eight press conference meetings
# from April 2011 to December 2012 (press release 2011-03-24, monetary20110324a.htm, "about 12:30 p.m., one hour and
# forty-five minutes earlier than for other FOMC meetings"; fomcpresconf20121212.htm "Released ... at 12:30 p.m.");
# 2:00 p.m. for every scheduled meeting from March 2013 (press release 2013-03-13, monetary20130313a.htm).
# 2020: the scheduled March 17-18 meeting was cancelled; the Committee met on Sunday 15 March (unscheduled, statement
# in the evening). Unscheduled actions are listed separately and are not traded except the 15 March 2020 replacement,
# which strategy 1 treats as the March 2020 decision (registered in advance).
SCHEDULED = """
2009-01-28 2009-03-18 2009-04-29 2009-06-24 2009-08-12 2009-09-23 2009-11-04 2009-12-16
2010-01-27 2010-03-16 2010-04-28 2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14
2011-01-26 2011-03-15 2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02 2011-12-13
2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12
2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18
2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17
2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16
2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14
2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
""".split()
REPLACEMENT = ["2020-03-15"]          # Sunday; replaced the cancelled 17-18 March 2020 meeting
PRESS_1230 = ["2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13",
              "2012-12-12"]
# Unscheduled actions with a statement 2009 to 2026 (not traded): 2010-05-09 (Sunday, dollar swap lines), 2019-10-04
# (released 2019-10-11), 2020-03-03 (released about 10:00), 2020-03-15 (see above), 2020-03-23 (notation vote),
# 2020-08-27 and 2025-08-22 (longer-run strategy statements, notation votes).


def release_hhmm(d):
    """New York statement release time (hour, minute) for a scheduled decision day string."""
    if d in PRESS_1230:
        return (12, 30)
    if d < "2013-03-01":
        return (14, 15)
    return (14, 0)

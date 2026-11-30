# Methodology

For each PV-capacity and consumption-scenario group, observations are sorted by UTC timestamp. Injection change is the difference between consecutive net injection values. Ramp rate is that change divided by actual elapsed hours. The first observation in each group has no preceding interval and therefore has no ramp rate. Export/import status is independently recalculated from the net-injection sign using the configured tolerance. Fluctuation thresholds are prototype analysis settings, not official grid standards.

# Data sources and method

[Beijing Multi-Site Air-Quality Data](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data), S. Chen and colleagues, DOI [10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only the first 4,096 hourly rows from Aotizhongxin, local station timestamp and temperature, are retained. The conversion multiplies the one-decimal Celsius field by 10 without imputation; missing is null. No sensor hardware characteristics are derived from those values.

Reproduce with the official archive:
```sh
curl -fL 'https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip' -o /tmp/hardwarebridge-uci.zip
python3 tools/ingest.py /tmp/hardwarebridge-uci.zip
```
The converter verifies the pinned SHA-256 before it opens the ZIP. Evidence points back to source hours. The hour samples are fed in order into an intentionally accelerated virtual clock; the elapsed virtual milliseconds cannot describe physical hardware timing.

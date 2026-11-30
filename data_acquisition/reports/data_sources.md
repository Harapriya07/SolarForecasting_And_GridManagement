# Data Source Research Report

**Research snapshot:** 28 November 2026  
**Project geography:** Five proposed Bhubaneswar pilot clusters.  
**Important:** Source availability is not the same as successful acquisition. See `data_availability.md` for execution status.

## 1. Selected automated sources

| Source | Geography | Time coverage / resolution | Variables | Format / access | Key / restriction | Suitability |
|---|---|---|---|---|---|---|
| NASA POWER Hourly Point API | Global gridded point series; request at the derived pilot centroid | Hourly; documentation states hourly UTC/LST series from 2001 to near-real-time | Hourly API solar and meteorological parameters; selected request uses all-sky surface shortwave, 2m temperature, RH, 10m wind, precipitation. Confirm each parameter and returned units in response metadata. | HTTPS GET; CSV; `https://power.larc.nasa.gov/api/temporal/hourly/point` | No API key documented for standard public API. Hourly API supports point data; max 15 parameters; UTC is explicit query option. | Strong independent historical model-derived baseline/context. Not station ground truth. |
| Open-Meteo Historical Weather API | Global grid point; one pilot-centroid request | ERA5 from 1940 (~0.25°); ERA5-Land from 1950 (~0.1°); newer model products also described. Hourly. | GHI (`shortwave_radiation`), direct horizontal radiation, DHI, DNI, GTI if tilt/azimuth set, temperature, RH, cloud cover, wind, precipitation. | HTTPS GET; JSON/CSV; `https://archive-api.open-meteo.com/v1/archive` | Free API intended for non-commercial use subject to terms/fair-use; attribution required. Commercial/self-hosted options exist. | Primary historical irradiance/weather source. Reanalysis is model-derived, not measured ground truth. |
| Open-Meteo Forecast API | Global forecast grid; one pilot-centroid request | Hourly forecast, 7 days default; up to 16 days documented | GHI, direct/diffuse radiation, DNI, temperature, RH, cloud cover, wind, precipitation | HTTPS GET; JSON/CSV; `https://api.open-meteo.com/v1/forecast` | No API key for documented free endpoint; terms/fair-use and attribution apply. | Primary short-term weather/irradiance forecast feed for 24-hour PV forecasts. Model output, not a local rooftop measurement. |
| NWIC Odisha Solar Radiation Telemetry Hourly | Odisha station network; Bhubaneswar proximity unknown until records/station metadata inspected | Resource labels 2021–2025 and 2026–2030; hourly per dataset description | Solar-radiation value(s); exact field names, sensor definition and units not exposed in landing-page metadata | CSV resources and portal API advertised; direct CSV links available on resource page | Resource metadata says `Other (Open)`; confirm terms and attribution. No API key stated on listing. | Highest priority regional source. Cannot use until station geography, units, quality, missingness and exact measurand are checked. |

### NASA POWER details

Official hourly API documentation states that outputs are hourly average values, with CSV, JSON, NetCDF and other formats. It documents UTC and Local Solar Time; UTC must be explicitly requested because the default is Local Solar Time. Hourly records are listed from 2001-01-01 to near real time. Precipitation is reported in mm/hour. NASA's tutorial demonstrates `T2M` and `ALLSKY_SFC_SW_DWN` on the hourly endpoint. The source is gridded/model-derived and must not be represented as a local weather-station observation.

Official documentation:
- https://power.larc.nasa.gov/docs/services/api/temporal/hourly/
- https://power.larc.nasa.gov/docs/tutorials/service-data-request/api/

### Open-Meteo details

The Forecast API documentation lists a default 7-day forecast and up to 16 days. It includes hourly temperature, relative humidity, precipitation, cloud cover, wind speed, and solar radiation variables. Solar variables include GHI, direct radiation, DHI, DNI and GTI. Radiation values are preceding-hour means in W/m²; precipitation is a preceding-hour sum in mm; wind units are configurable (pipeline requests m/s). The 15-minute solar radiation products are not documented as available for India in the same way as Europe/North America; use hourly data for this project.

Historical Weather API documents ERA5 and ERA5-Land reanalysis. Historical Forecast API is a distinct archive of past operational forecast model output; it should be used for forecast-skill analysis where suitable, not confused with observed truth.

Official documentation:
- https://open-meteo.com/en/docs
- https://open-meteo.com/en/docs/historical-weather-api
- https://open-meteo.com/en/docs/historical-forecast-api
- https://open-meteo.com/en/docs/previous-runs-api
- https://open-meteo.com/en/terms

## 2. India-specific / manual sources

| Source | Coverage / data | Time resolution | Access / format | Restrictions | Suitability |
|---|---|---|---|---|---|
| IMD Data Service Portal | Historical surface, rainfall, radiation and other observations for listed stations; hourly global/direct/diffuse solar radiation is described for selected stations | Hourly solar radiation at selected stations; other datasets vary | Online data availability and cost estimation; registration/enrolment and data request workflow; downloadable after approval/payment where applicable | Data charges may apply; IMD portal disclaimer says commercial reproduction requires permission unless obtained | Potential high-value measured station source. Need confirm Bhubaneswar station availability and records before requesting. |
| MOSDAC (ISRO/SAC) | Satellite meteorological/oceanographic products and in-situ data orders | Product-dependent; no specific Bhubaneswar hourly irradiance product confirmed in this research | Open-data downloads anonymous; broader access requires registration and approval; in-situ/satellite data ordering through portal | Some data require account approval, order, agreement; standing order privileges are restricted | Worth exploring if a suitable surface solar radiation product and metadata are available. Not part of automatic MVP ingestion yet. |
| VEDAS (ISRO/SAC) | Earth-observation visualization and thematic services | Product-dependent | Public web services; public download page provides software/apps and contacts | No verified hourly Bhubaneswar irradiance export endpoint found | Contextual satellite/EO source; not selected for automated acquisition. |
| NITI Aayog India Climate & Energy Dashboard (ICEED) | India irradiance dashboard with location selection and daily/monthly views | Daily/monthly display, not verified hourly | Interactive dashboard with XLS export controls | No documented public hourly API verified; data source/derivation details require inspection of the downloaded workbook | Useful climatological context, not the hourly forecast input. |

Official URLs:
- IMD: https://dsp.imdpune.gov.in/
- IMD data availability: https://dsp.imdpune.gov.in/home_availability.php
- IMD radiation request information: https://dsp.imdpune.gov.in/data_request_form_dsp.php
- MOSDAC FAQ: https://www.mosdac.gov.in/faq-page?language=en
- VEDAS: https://vedas.sac.gov.in/
- VEDAS downloads: https://vedas.sac.gov.in/en/download.html
- NITI ICEED irradiance: https://iced.niti.gov.in/energy/fuel-sources/solar/irradiance/

## 3. Rooftop PV, load and grid datasets

| Source | What is available publicly | What is not established | Suitability |
|---|---|---|---|
| OERC FY 2026–27 TPCODL tariff order (Case C-133/2025) | TPCODL-reported aggregate rooftop solar counts/capacity/generation capacity: FY 2024–25 1,945 installations; FY 2025–26 9,588 installations, cumulative installed solar capacity 30.318 MW and cumulative generation capacity 38.73 MU. | Not hourly output, not cluster/neighbourhood allocation, not inverter/export time series. The figures must be interpreted in the report's stated table context. | Regional context only. Never allocate these totals across the five clusters without actual evidence. |
| PM Surya Ghar national/state dashboards | Public scheme-level/state-level reporting may provide installation and capacity aggregates; official government question response has Odisha state counts by periods. | No verified open cluster/neighbourhood-level installation inventory or hourly PV generation time series identified. | Contextual deployment evidence only. |
| TPCODL GIS portals | TPCODL portal lists 33kV, eGIS, feeder energy audit and power map applications. Page identifies employee/configured access for key network tools. | No openly downloadable public feeder topology, feeder loading, voltage, reverse-flow or injection telemetry dataset verified. | Requires authorized utility access and data-sharing permission. |
| NITI ICEED electricity distribution pages | Dashboard links to demand, hourly demand curve, consumer count, connected load, electricity sales and consumption categories. | No verified public Bhubaneswar neighbourhood-level hourly consumption series established. | Macro/context only; inspect specific downloadable data before considering. |
| IMD station data | Potential station measurements including weather/radiation if station and period available. | Not rooftop PV generation or consumer demand. | Useful for weather validation, not load/export truth. |

Official references:
- OERC order: https://www.orierc.org/Orders/2025/C-133-2025.pdf
- TPCODL GIS portal: https://gis.tpcentralodisha.com/
- NITI ICEED: https://iced.niti.gov.in/
- PM Surya Ghar: https://pmsuryaghar.gov.in/

## 4. Geographic reference points

Coordinates are approximate neighbourhood markers for visualization and query-centroid construction only. They are not surveyed cluster polygons, utility service boundaries, PV system coordinates or official administrative centroids.

| Pilot area | Approx. latitude | Approx. longitude | Coordinate reference |
|---|---:|---:|---|
| Patia | 20.3500 | 85.8180 | https://geolocale.io/en/india/bhubaneswar/patia |
| Chandrasekharpur | 20.3200 | 85.8180 | https://geolocale.io/en/india/bhubaneswar/chandrasekharpur |
| Nayapalli | 20.2832 | 85.8187 | https://geolocale.io/en/india/bhubaneswar/nayapalli |
| Khandagiri | 20.2661 | 85.7832 | https://geolocale.io/en/india/bhubaneswar/khandagiri |
| Saheed Nagar | 20.2870 | 85.8450 | https://geolocale.io/en/india/bhubaneswar/saheed-nagar |

The pipeline uses the arithmetic centroid of these five approximate markers (20.30126, 85.81658) for one weather query. This centroid is calculated for the project and is not an externally sourced official coordinate.

## 5. Classification and reliability

- NASA POWER: retrospective gridded model-derived/reanalysis product.
- Open-Meteo historical weather: reanalysis/model-derived product.
- Open-Meteo historical forecast: archived operational forecast model output.
- Open-Meteo current forecast: forecast.
- NWIC Odisha resource: provider describes it as telemetry-based measurement; exact station/sensor/units remain unverified until downloaded.
- IMD radiation station data: measured station observations if the selected product is confirmed as such.
- MOSDAC: satellite-derived products or in-situ observations depending on the specific product; classify product by metadata, not portal name.
- ICEED: dashboard-derived/aggregated irradiance; methodology must be inspected before treating as direct measurement.
- OERC/TPCODL deployment figures: reported administrative aggregates, not interval generation measurements.

# Phase 5C · Local lab results

[Conditions and limitations](../05C-review.md#c4--performance-privacy-and-transfer) · [60 measurements](lab.json) · [First traffic round](traffic.json)

## Paint and readiness

Milliseconds as median / nearest-rank p75 / worst, with five visits per row. CLS is unitless.

| Profile and route | Visit | Shell | LCP | Usable | CLS |
| --- | --- | --- | --- | --- | --- |
| Mobile home | cold | 1014.7 / 1018.7 / 1020.8 | 2068.0 / 2068.0 / 2076.0 | 2050.7 / 2051.4 / 2057.9 | 0.0009 / 0.0009 / 0.0009 |
| Mobile home | warm | 887.7 / 889.2 / 890.0 | 1864.0 / 1864.0 / 1868.0 | 1861.9 / 1862.4 / 1871.0 | 0.0009 / 0.0009 / 0.0009 |
| Mobile detail | cold | 1008.3 / 1011.3 / 1014.8 | 2052.0 / 2056.0 / 2060.0 | 2038.9 / 2043.5 / 2046.7 | 0.0009 / 0.0009 / 0.0009 |
| Mobile detail | warm | 885.4 / 885.8 / 886.0 | 1860.0 / 1860.0 / 1880.0 | 1859.2 / 1859.5 / 1877.2 | 0.0009 / 0.0009 / 0.0009 |
| Mobile results | cold | 1005.9 / 1007.1 / 1015.6 | 2080.0 / 2080.0 / 2088.0 | 2068.8 / 2069.0 / 2076.8 | 0.0009 / 0.0009 / 0.0009 |
| Mobile results | warm | 886.2 / 901.4 / 905.1 | 1880.0 / 1892.0 / 1892.0 | 1876.6 / 1890.5 / 1891.3 | 0.0009 / 0.0009 / 0.0009 |
| Desktop home | cold | 56.6 / 57.5 / 57.5 | 124.0 / 124.0 / 132.0 | 94.1 / 99.2 / 110.2 | 0.0001 / 0.0001 / 0.0001 |
| Desktop home | warm | 20.1 / 20.4 / 21.1 | 52.0 / 60.0 / 60.0 | 58.9 / 59.0 / 59.7 | 0.0001 / 0.0001 / 0.0001 |
| Desktop detail | cold | 57.2 / 57.8 / 58.0 | 112.0 / 112.0 / 112.0 | 94.5 / 97.7 / 103.3 | 0.0001 / 0.0001 / 0.0001 |
| Desktop detail | warm | 20.4 / 20.5 / 21.1 | 60.0 / 60.0 / 60.0 | 59.3 / 59.3 / 60.1 | 0.0001 / 0.0001 / 0.0001 |
| Desktop results | cold | 56.3 / 56.5 / 59.3 | 116.0 / 116.0 / 120.0 | 99.7 / 103.6 / 106.7 | 0.0001 / 0.0001 / 0.0001 |
| Desktop results | warm | 23.0 / 23.3 / 24.2 | 60.0 / 60.0 / 60.0 | 59.2 / 59.2 / 59.9 | 0.0001 / 0.0001 / 0.0001 |

| Interaction proxy · ms | Open search (30) | Sort Results (10) | Follow link (30) |
| --- | --- | --- | --- |
| Mobile | 29.2 / 30.2 / 44.5 | 23.4 / 34.8 / 36.6 | 35.9 / 62.1 / 65.0 |
| Desktop | 30.2 / 30.6 / 31.8 | 21.7 / 22.1 / 36.1 | 36.0 / 41.6 / 47.9 |

## Browser transfer

| Path | Encoded body bytes | Decoded bytes | Resource Timing transferSize |
| --- | ---: | ---: | ---: |
| / | 346 | 560 | 646 |
| /assets/index-CKIMjzRh.js | 98,359 | 326,631 | 98,659 |
| /assets/index-Dt75R7eV.css | 4,467 | 16,194 | 4,767 |
| /current.json | 152,401 | 152,401 | 152,701 |

Shell 103,172 bytes. Initial body total 255,573 bytes. Browser transferSize sum 256,773 bytes.

## HTTP traffic

| Profile | Clients | Reads | 200 / 304 / deliberate 503 | Body bytes | p50 / p95 / worst ms |
| --- | ---: | ---: | --- | ---: | --- |
| normal | 10 | 10 | 7 / 3 / 0 | 1,066,807 | 53.3 / 184.1 / 184.1 |
| busy | 25 | 25 | 21 / 4 / 0 | 3,200,409 | 95.1 / 147.0 / 151.5 |
| stress | 25 | 250 | 167 / 83 / 0 | 25,450,800 | 81.1 / 134.5 / 155.4 |
| viral | 50 | 1,000 | 634 / 316 / 50 | 96,620,966 | 144.8 / 266.2 / 281.4 |

## Monthly scenarios

| Profile | Visits incl bots | Document opportunities | One load per visit | All changed | No cache, full reloads | Reloads plus retry margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 1,125 | 4,500 | 344,467,820 | 862,277,195 | 1,220,850,695 | 1,337,701,745 |
| busy | 9,300 | 55,800 | 2,487,662,255 | 9,621,924,755 | 14,562,270,755 | 18,184,653,305 |
| stress | 55,800 | 558,000 | 14,585,283,812 | 91,635,318,812 | 144,991,055,612 | 217,438,706,612 |
| viral | 939,300 | 9,393,000 | 244,002,845,312 | 1,541,011,767,812 | 2,439,166,670,612 | 3,658,702,129,112 |

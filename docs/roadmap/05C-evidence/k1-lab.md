# Phase 5C · Local verification at 5af1cc2

1 January 2027 · [Reproduction](../05C-review.md#candidate-commands) · [Conditions](../05C-review.md#c4--performance-privacy-and-transfer) · [60 visits](k1-lab.json) · [Traffic shown](k1-traffic.json) · [Round two](k1-traffic-2.json) · [Round three](k1-traffic-3.json) · [Earlier measurements](lab.md)

## Paint and readiness

Milliseconds as median / nearest-rank p75 / worst, with five visits per row. CLS is unitless.

| Profile and route | Visit | Shell | LCP | Usable | CLS |
| --- | --- | --- | --- | --- | --- |
| Mobile home | cold | 1025.8 / 1026.7 / 1027.7 | 2084.0 / 2084.0 / 2092.0 | 2067.2 / 2068.6 / 2073.8 | 0.0009 / 0.0009 / 0.0009 |
| Mobile home | warm | 893.0 / 894.8 / 896.0 | 1872.0 / 1876.0 / 1876.0 | 1873.4 / 1874.0 / 1875.2 | 0.0009 / 0.0009 / 0.0009 |
| Mobile detail | cold | 1017.7 / 1024.2 / 1028.4 | 2068.0 / 2076.0 / 2088.0 | 2054.6 / 2063.1 / 2072.7 | 0.0009 / 0.0009 / 0.0009 |
| Mobile detail | warm | 892.8 / 893.4 / 904.8 | 1872.0 / 1876.0 / 1880.0 | 1875.3 / 1875.8 / 1877.2 | 0.0009 / 0.0009 / 0.0009 |
| Mobile results | cold | 1020.7 / 1024.2 / 1024.5 | 2096.0 / 2096.0 / 2100.0 | 2085.0 / 2088.3 / 2090.0 | 0.0009 / 0.0009 / 0.0009 |
| Mobile results | warm | 892.6 / 896.9 / 897.5 | 1888.0 / 1888.0 / 1892.0 | 1884.4 / 1885.7 / 1889.8 | 0.0009 / 0.0009 / 0.0009 |
| Desktop home | cold | 57.7 / 58.4 / 61.3 | 132.0 / 132.0 / 140.0 | 106.0 / 109.0 / 110.5 | 0.0001 / 0.0001 / 0.0001 |
| Desktop home | warm | 21.2 / 21.4 / 22.8 | 60.0 / 60.0 / 64.0 | 59.5 / 60.0 / 60.1 | 0.0001 / 0.0001 / 0.0001 |
| Desktop detail | cold | 61.0 / 61.6 / 65.4 | 116.0 / 120.0 / 120.0 | 100.0 / 102.7 / 108.2 | 0.0001 / 0.0001 / 0.0001 |
| Desktop detail | warm | 20.5 / 21.2 / 22.2 | 60.0 / 60.0 / 60.0 | 58.5 / 59.1 / 59.3 | 0.0001 / 0.0001 / 0.0001 |
| Desktop results | cold | 58.5 / 58.9 / 59.2 | 120.0 / 120.0 / 120.0 | 104.3 / 104.3 / 107.4 | 0.0001 / 0.0001 / 0.0001 |
| Desktop results | warm | 23.9 / 24.7 / 25.1 | 60.0 / 60.0 / 60.0 | 57.1 / 58.0 / 58.5 | 0.0001 / 0.0001 / 0.0001 |

| Interaction proxy · ms | Open search (30) | Sort Results (10) | Follow link (30) |
| --- | --- | --- | --- |
| Mobile | 28.8 / 29.9 / 31.7 | 22.5 / 23.1 / 35.5 | 37.0 / 63.8 / 68.3 |
| Desktop | 29.9 / 30.4 / 31.7 | 22.0 / 22.9 / 23.7 | 35.1 / 40.9 / 42.3 |

## Browser transfer

| Path | Encoded body bytes | Decoded bytes | Resource Timing transferSize |
| --- | ---: | ---: | ---: |
| / | 345 | 560 | 645 |
| /assets/index-CfTf1KPJ.js | 98,747 | 327,625 | 99,047 |
| /assets/index-Dt75R7eV.css | 4,467 | 16,194 | 4,767 |
| /current.json | 152,401 | 152,401 | 152,701 |

Shell 103,559 bytes. Initial body total 255,960 bytes. Browser transferSize sum 257,160 bytes.

## HTTP traffic

| Profile | Clients | Reads | 200 / 304 / deliberate 503 | Body bytes | p50 / p95 / worst ms |
| --- | ---: | ---: | --- | ---: | --- |
| normal | 10 | 10 | 7 / 3 / 0 | 1,066,807 | 61.1 / 175.7 / 175.7 |
| busy | 25 | 25 | 20 / 5 / 0 | 3,048,009 | 94.4 / 150.4 / 150.5 |
| stress | 25 | 250 | 167 / 83 / 0 | 25,450,800 | 78.7 / 138.8 / 152.2 |
| viral | 50 | 1,000 | 634 / 316 / 50 | 96,620,966 | 143.8 / 272.5 / 287.4 |

## Monthly scenarios

| Profile | Visits incl bots | Document opportunities | One load per visit | All changed | No cache, full reloads | Reloads plus retry margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 1,125 | 4,500 | 344,903,195 | 862,712,570 | 1,222,592,195 | 1,339,617,395 |
| busy | 9,300 | 55,800 | 2,491,261,355 | 9,625,523,855 | 14,583,865,355 | 18,211,646,555 |
| stress | 55,800 | 558,000 | 14,606,878,412 | 91,656,913,412 | 145,207,001,612 | 217,762,625,612 |
| viral | 939,300 | 9,393,000 | 244,366,354,412 | 1,541,375,276,912 | 2,442,801,761,612 | 3,664,154,765,612 |

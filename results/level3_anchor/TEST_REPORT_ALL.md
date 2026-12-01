# Level 3 grounding, test pages, all routes (exploratory)

GPU routes scored with the frozen functions of `src/level3_score.py`; Opus G1 on OCRia-1 text: `results/20261201-ocria_claude-opus-5-5_test_G1`. R1 is paired by maximum IoU (in its favour). R2c, R3c and R4c share one extraction (frozen Opus G1 on dots.mocr).

## Grounded value F1 (field + value + box right)

| book   |   pages |   tp |   fp |   fn |   grounded_value_F1 |    lo |    hi | route                           |
|:-------|--------:|-----:|-----:|-----:|--------------------:|------:|------:|:--------------------------------|
| Butler |       7 |   83 |   55 |   54 |               0.604 | 0.344 | 0.817 | R1_opus_V3_image                |
| Reeve  |       9 |   53 |  164 |  160 |               0.247 | 0.096 | 0.633 | R1_opus_V3_image                |
| Butler |       7 |  101 |   35 |   36 |               0.74  | 0.631 | 0.853 | R3c_opusG1_dots_nano_anchor     |
| Reeve  |       9 |  126 |   89 |   87 |               0.589 | 0.545 | 0.692 | R3c_opusG1_dots_nano_anchor     |
| Butler |       7 |  100 |   36 |   37 |               0.733 | 0.585 | 0.881 | R4c_opusG1_dots_hocr_anchor     |
| Reeve  |       9 |  187 |   28 |   26 |               0.874 | 0.763 | 0.926 | R4c_opusG1_dots_hocr_anchor     |
| Butler |       7 |   54 |   83 |   83 |               0.394 | 0.276 | 0.528 | R2_ocria_text_ocria_attention   |
| Reeve  |       9 |   35 |  180 |  178 |               0.164 | 0.127 | 0.202 | R2_ocria_text_ocria_attention   |
| Butler |       7 |   54 |   82 |   83 |               0.396 | 0.291 | 0.514 | R2c_opusG1_dots_ocria_attention |
| Reeve  |       9 |   36 |  179 |  177 |               0.168 | 0.132 | 0.211 | R2c_opusG1_dots_ocria_attention |
| Butler |       7 |   98 |   39 |   39 |               0.715 | 0.595 | 0.854 | R3_ocria_text_nano_anchor       |
| Reeve  |       9 |  120 |   95 |   93 |               0.561 | 0.518 | 0.63  | R3_ocria_text_nano_anchor       |

## Box quality on value-correct predictions (both books)

| subset         | book   |   value_correct |   coverage |   strict_hit_among_boxed |   wrong_box_rate |   hit_among_all |   box_missing |   box_ambiguous | route                           |
|:---------------|:-------|----------------:|-----------:|-------------------------:|-----------------:|----------------:|--------------:|----------------:|:--------------------------------|
| all            | both   |             343 |      1     |                    0.397 |            0.367 |           0.397 |             0 |               0 | R1_opus_V3_image                |
| multi_box      | both   |              10 |      1     |                    0.2   |            0.4   |           0.2   |             0 |               0 | R1_opus_V3_image                |
| hocr_no_target | both   |              19 |      1     |                    0.579 |            0.316 |           0.579 |             0 |               0 | R1_opus_V3_image                |
| damaged_legacy | both   |             122 |      1     |                    0.525 |            0.279 |           0.525 |             0 |               0 | R1_opus_V3_image                |
| all            | both   |             339 |      0.941 |                    0.712 |            0.031 |           0.67  |             6 |              14 | R3c_opusG1_dots_nano_anchor     |
| multi_box      | both   |              10 |      0.9   |                    0.444 |            0.111 |           0.4   |             1 |               0 | R3c_opusG1_dots_nano_anchor     |
| hocr_no_target | both   |              17 |      0.941 |                    0.812 |            0     |           0.765 |             0 |               1 | R3c_opusG1_dots_nano_anchor     |
| damaged_legacy | both   |             119 |      0.899 |                    0.738 |            0.037 |           0.664 |             3 |               9 | R3c_opusG1_dots_nano_anchor     |
| all            | both   |             339 |      0.879 |                    0.963 |            0.017 |           0.847 |            35 |               6 | R4c_opusG1_dots_hocr_anchor     |
| multi_box      | both   |              10 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor     |
| hocr_no_target | both   |              17 |      0.529 |                    0.778 |            0     |           0.412 |             8 |               0 | R4c_opusG1_dots_hocr_anchor     |
| damaged_legacy | both   |             119 |      0.773 |                    0.924 |            0.043 |           0.714 |            26 |               1 | R4c_opusG1_dots_hocr_anchor     |
| all            | both   |             322 |      0.997 |                    0.277 |            0.115 |           0.276 |             1 |               0 | R2_ocria_text_ocria_attention   |
| multi_box      | both   |               9 |      1     |                    0.556 |            0.111 |           0.556 |             0 |               0 | R2_ocria_text_ocria_attention   |
| hocr_no_target | both   |              11 |      1     |                    0.364 |            0.091 |           0.364 |             0 |               0 | R2_ocria_text_ocria_attention   |
| damaged_legacy | both   |             106 |      0.991 |                    0.276 |            0.124 |           0.274 |             1 |               0 | R2_ocria_text_ocria_attention   |
| all            | both   |             339 |      0.997 |                    0.266 |            0.124 |           0.265 |             1 |               0 | R2c_opusG1_dots_ocria_attention |
| multi_box      | both   |              10 |      1     |                    0.5   |            0.1   |           0.5   |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| hocr_no_target | both   |              17 |      1     |                    0.412 |            0.118 |           0.412 |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| damaged_legacy | both   |             119 |      0.992 |                    0.263 |            0.136 |           0.261 |             1 |               0 | R2c_opusG1_dots_ocria_attention |
| all            | both   |             322 |      0.947 |                    0.715 |            0.033 |           0.677 |             6 |              11 | R3_ocria_text_nano_anchor       |
| multi_box      | both   |               9 |      0.889 |                    0.5   |            0     |           0.444 |             1 |               0 | R3_ocria_text_nano_anchor       |
| hocr_no_target | both   |              11 |      1     |                    0.727 |            0     |           0.727 |             0 |               0 | R3_ocria_text_nano_anchor       |
| damaged_legacy | both   |             106 |      0.915 |                    0.763 |            0.041 |           0.698 |             3 |               6 | R3_ocria_text_nano_anchor       |

Per book:

| subset         | book   |   value_correct |   coverage |   strict_hit_among_boxed |   wrong_box_rate |   hit_among_all |   box_missing |   box_ambiguous | route                           |
|:---------------|:-------|----------------:|-----------:|-------------------------:|-----------------:|----------------:|--------------:|----------------:|:--------------------------------|
| all            | Butler |             132 |      1     |                    0.629 |            0.167 |           0.629 |             0 |               0 | R1_opus_V3_image                |
| all            | Reeve  |             211 |      1     |                    0.251 |            0.493 |           0.251 |             0 |               0 | R1_opus_V3_image                |
| multi_box      | Butler |               6 |      1     |                    0.333 |            0.167 |           0.333 |             0 |               0 | R1_opus_V3_image                |
| multi_box      | Reeve  |               4 |      1     |                    0     |            0.75  |           0     |             0 |               0 | R1_opus_V3_image                |
| hocr_no_target | Butler |              13 |      1     |                    0.769 |            0.154 |           0.769 |             0 |               0 | R1_opus_V3_image                |
| hocr_no_target | Reeve  |               6 |      1     |                    0.167 |            0.667 |           0.167 |             0 |               0 | R1_opus_V3_image                |
| damaged_legacy | Butler |              50 |      1     |                    0.82  |            0.1   |           0.82  |             0 |               0 | R1_opus_V3_image                |
| damaged_legacy | Reeve  |              72 |      1     |                    0.319 |            0.403 |           0.319 |             0 |               0 | R1_opus_V3_image                |
| all            | Butler |             130 |      0.946 |                    0.821 |            0     |           0.777 |             0 |               7 | R3c_opusG1_dots_nano_anchor     |
| all            | Reeve  |             209 |      0.938 |                    0.643 |            0.051 |           0.603 |             6 |               7 | R3c_opusG1_dots_nano_anchor     |
| multi_box      | Butler |               6 |      1     |                    0.667 |            0     |           0.667 |             0 |               0 | R3c_opusG1_dots_nano_anchor     |
| multi_box      | Reeve  |               4 |      0.75  |                    0     |            0.333 |           0     |             1 |               0 | R3c_opusG1_dots_nano_anchor     |
| hocr_no_target | Butler |              12 |      0.917 |                    1     |            0     |           0.917 |             0 |               1 | R3c_opusG1_dots_nano_anchor     |
| hocr_no_target | Reeve  |               5 |      1     |                    0.4   |            0     |           0.4   |             0 |               0 | R3c_opusG1_dots_nano_anchor     |
| damaged_legacy | Butler |              48 |      0.854 |                    0.927 |            0     |           0.792 |             0 |               7 | R3c_opusG1_dots_nano_anchor     |
| damaged_legacy | Reeve  |              71 |      0.93  |                    0.621 |            0.061 |           0.577 |             3 |               2 | R3c_opusG1_dots_nano_anchor     |
| all            | Butler |             130 |      0.831 |                    0.926 |            0.037 |           0.769 |            21 |               1 | R4c_opusG1_dots_hocr_anchor     |
| all            | Reeve  |             209 |      0.909 |                    0.984 |            0.005 |           0.895 |            14 |               5 | R4c_opusG1_dots_hocr_anchor     |
| multi_box      | Butler |               6 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor     |
| multi_box      | Reeve  |               4 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor     |
| hocr_no_target | Butler |              12 |      0.333 |                    1     |            0     |           0.333 |             8 |               0 | R4c_opusG1_dots_hocr_anchor     |
| hocr_no_target | Reeve  |               5 |      1     |                    0.6   |            0     |           0.6   |             0 |               0 | R4c_opusG1_dots_hocr_anchor     |
| damaged_legacy | Butler |              48 |      0.604 |                    0.828 |            0.138 |           0.5   |            18 |               1 | R4c_opusG1_dots_hocr_anchor     |
| damaged_legacy | Reeve  |              71 |      0.887 |                    0.968 |            0     |           0.859 |             8 |               0 | R4c_opusG1_dots_hocr_anchor     |
| all            | Butler |             125 |      0.992 |                    0.435 |            0.016 |           0.432 |             1 |               0 | R2_ocria_text_ocria_attention   |
| all            | Reeve  |             197 |      1     |                    0.178 |            0.178 |           0.178 |             0 |               0 | R2_ocria_text_ocria_attention   |
| multi_box      | Butler |               6 |      1     |                    0.833 |            0     |           0.833 |             0 |               0 | R2_ocria_text_ocria_attention   |
| multi_box      | Reeve  |               3 |      1     |                    0     |            0.333 |           0     |             0 |               0 | R2_ocria_text_ocria_attention   |
| hocr_no_target | Butler |               6 |      1     |                    0.5   |            0     |           0.5   |             0 |               0 | R2_ocria_text_ocria_attention   |
| hocr_no_target | Reeve  |               5 |      1     |                    0.2   |            0.2   |           0.2   |             0 |               0 | R2_ocria_text_ocria_attention   |
| damaged_legacy | Butler |              44 |      0.977 |                    0.488 |            0.023 |           0.477 |             1 |               0 | R2_ocria_text_ocria_attention   |
| damaged_legacy | Reeve  |              62 |      1     |                    0.129 |            0.194 |           0.129 |             0 |               0 | R2_ocria_text_ocria_attention   |
| all            | Butler |             130 |      0.992 |                    0.419 |            0.023 |           0.415 |             1 |               0 | R2c_opusG1_dots_ocria_attention |
| all            | Reeve  |             209 |      1     |                    0.172 |            0.187 |           0.172 |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| multi_box      | Butler |               6 |      1     |                    0.833 |            0     |           0.833 |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| multi_box      | Reeve  |               4 |      1     |                    0     |            0.25  |           0     |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| hocr_no_target | Butler |              12 |      1     |                    0.417 |            0.083 |           0.417 |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| hocr_no_target | Reeve  |               5 |      1     |                    0.4   |            0.2   |           0.4   |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| damaged_legacy | Butler |              48 |      0.979 |                    0.447 |            0.043 |           0.438 |             1 |               0 | R2c_opusG1_dots_ocria_attention |
| damaged_legacy | Reeve  |              71 |      1     |                    0.141 |            0.197 |           0.141 |             0 |               0 | R2c_opusG1_dots_ocria_attention |
| all            | Butler |             125 |      0.968 |                    0.81  |            0.017 |           0.784 |             0 |               4 | R3_ocria_text_nano_anchor       |
| all            | Reeve  |             197 |      0.934 |                    0.652 |            0.043 |           0.609 |             6 |               7 | R3_ocria_text_nano_anchor       |
| multi_box      | Butler |               6 |      1     |                    0.667 |            0     |           0.667 |             0 |               0 | R3_ocria_text_nano_anchor       |
| multi_box      | Reeve  |               3 |      0.667 |                    0     |            0     |           0     |             1 |               0 | R3_ocria_text_nano_anchor       |
| hocr_no_target | Butler |               6 |      1     |                    1     |            0     |           1     |             0 |               0 | R3_ocria_text_nano_anchor       |
| hocr_no_target | Reeve  |               5 |      1     |                    0.4   |            0     |           0.4   |             0 |               0 | R3_ocria_text_nano_anchor       |
| damaged_legacy | Butler |              44 |      0.909 |                    0.9   |            0.05  |           0.818 |             0 |               4 | R3_ocria_text_nano_anchor       |
| damaged_legacy | Reeve  |              62 |      0.919 |                    0.667 |            0.035 |           0.613 |             3 |               2 | R3_ocria_text_nano_anchor       |

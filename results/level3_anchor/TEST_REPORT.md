# Level 3 grounding, test pages (exploratory)

Gold: the author's boxes on blank scans (350 primary mentions). Union IoU >= 0.5 = right box. Plan frozen before these routes ran: `data/level3/FREEZE_level3.json`. R1 has no text positions; its values are paired with value-equal gold mentions by maximum IoU (in its favour).

## Grounded value F1 (field + value + box right)

| book   |   pages |   tp |   fp |   fn |   grounded_value_F1 |    lo |    hi | route                       |
|:-------|--------:|-----:|-----:|-----:|--------------------:|------:|------:|:----------------------------|
| Butler |       7 |   83 |   55 |   54 |               0.604 | 0.344 | 0.817 | R1_opus_V3_image            |
| Reeve  |       9 |   53 |  164 |  160 |               0.247 | 0.096 | 0.633 | R1_opus_V3_image            |
| Butler |       7 |  101 |   35 |   36 |               0.74  | 0.631 | 0.853 | R3c_opusG1_dots_nano_anchor |
| Reeve  |       9 |  126 |   89 |   87 |               0.589 | 0.545 | 0.692 | R3c_opusG1_dots_nano_anchor |
| Butler |       7 |  100 |   36 |   37 |               0.733 | 0.585 | 0.881 | R4c_opusG1_dots_hocr_anchor |
| Reeve  |       9 |  187 |   28 |   26 |               0.874 | 0.763 | 0.926 | R4c_opusG1_dots_hocr_anchor |

## Box quality on value-correct predictions

| subset         | book   |   value_correct |   coverage |   strict_hit_among_boxed |   wrong_box_rate |   hit_among_all |   box_missing |   box_ambiguous | route                       |
|:---------------|:-------|----------------:|-----------:|-------------------------:|-----------------:|----------------:|--------------:|----------------:|:----------------------------|
| all            | both   |             343 |      1     |                    0.397 |            0.367 |           0.397 |             0 |               0 | R1_opus_V3_image            |
| multi_box      | both   |              10 |      1     |                    0.2   |            0.4   |           0.2   |             0 |               0 | R1_opus_V3_image            |
| hocr_no_target | both   |              19 |      1     |                    0.579 |            0.316 |           0.579 |             0 |               0 | R1_opus_V3_image            |
| damaged_legacy | both   |             122 |      1     |                    0.525 |            0.279 |           0.525 |             0 |               0 | R1_opus_V3_image            |
| all            | both   |             339 |      0.941 |                    0.712 |            0.031 |           0.67  |             6 |              14 | R3c_opusG1_dots_nano_anchor |
| multi_box      | both   |              10 |      0.9   |                    0.444 |            0.111 |           0.4   |             1 |               0 | R3c_opusG1_dots_nano_anchor |
| hocr_no_target | both   |              17 |      0.941 |                    0.812 |            0     |           0.765 |             0 |               1 | R3c_opusG1_dots_nano_anchor |
| damaged_legacy | both   |             119 |      0.899 |                    0.738 |            0.037 |           0.664 |             3 |               9 | R3c_opusG1_dots_nano_anchor |
| all            | both   |             339 |      0.879 |                    0.963 |            0.017 |           0.847 |            35 |               6 | R4c_opusG1_dots_hocr_anchor |
| multi_box      | both   |              10 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor |
| hocr_no_target | both   |              17 |      0.529 |                    0.778 |            0     |           0.412 |             8 |               0 | R4c_opusG1_dots_hocr_anchor |
| damaged_legacy | both   |             119 |      0.773 |                    0.924 |            0.043 |           0.714 |            26 |               1 | R4c_opusG1_dots_hocr_anchor |

Per book:

| subset         | book   |   value_correct |   coverage |   strict_hit_among_boxed |   wrong_box_rate |   hit_among_all |   box_missing |   box_ambiguous | route                       |
|:---------------|:-------|----------------:|-----------:|-------------------------:|-----------------:|----------------:|--------------:|----------------:|:----------------------------|
| all            | Butler |             132 |      1     |                    0.629 |            0.167 |           0.629 |             0 |               0 | R1_opus_V3_image            |
| all            | Reeve  |             211 |      1     |                    0.251 |            0.493 |           0.251 |             0 |               0 | R1_opus_V3_image            |
| multi_box      | Butler |               6 |      1     |                    0.333 |            0.167 |           0.333 |             0 |               0 | R1_opus_V3_image            |
| multi_box      | Reeve  |               4 |      1     |                    0     |            0.75  |           0     |             0 |               0 | R1_opus_V3_image            |
| hocr_no_target | Butler |              13 |      1     |                    0.769 |            0.154 |           0.769 |             0 |               0 | R1_opus_V3_image            |
| hocr_no_target | Reeve  |               6 |      1     |                    0.167 |            0.667 |           0.167 |             0 |               0 | R1_opus_V3_image            |
| damaged_legacy | Butler |              50 |      1     |                    0.82  |            0.1   |           0.82  |             0 |               0 | R1_opus_V3_image            |
| damaged_legacy | Reeve  |              72 |      1     |                    0.319 |            0.403 |           0.319 |             0 |               0 | R1_opus_V3_image            |
| all            | Butler |             130 |      0.946 |                    0.821 |            0     |           0.777 |             0 |               7 | R3c_opusG1_dots_nano_anchor |
| all            | Reeve  |             209 |      0.938 |                    0.643 |            0.051 |           0.603 |             6 |               7 | R3c_opusG1_dots_nano_anchor |
| multi_box      | Butler |               6 |      1     |                    0.667 |            0     |           0.667 |             0 |               0 | R3c_opusG1_dots_nano_anchor |
| multi_box      | Reeve  |               4 |      0.75  |                    0     |            0.333 |           0     |             1 |               0 | R3c_opusG1_dots_nano_anchor |
| hocr_no_target | Butler |              12 |      0.917 |                    1     |            0     |           0.917 |             0 |               1 | R3c_opusG1_dots_nano_anchor |
| hocr_no_target | Reeve  |               5 |      1     |                    0.4   |            0     |           0.4   |             0 |               0 | R3c_opusG1_dots_nano_anchor |
| damaged_legacy | Butler |              48 |      0.854 |                    0.927 |            0     |           0.792 |             0 |               7 | R3c_opusG1_dots_nano_anchor |
| damaged_legacy | Reeve  |              71 |      0.93  |                    0.621 |            0.061 |           0.577 |             3 |               2 | R3c_opusG1_dots_nano_anchor |
| all            | Butler |             130 |      0.831 |                    0.926 |            0.037 |           0.769 |            21 |               1 | R4c_opusG1_dots_hocr_anchor |
| all            | Reeve  |             209 |      0.909 |                    0.984 |            0.005 |           0.895 |            14 |               5 | R4c_opusG1_dots_hocr_anchor |
| multi_box      | Butler |               6 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor |
| multi_box      | Reeve  |               4 |      1     |                    1     |            0     |           1     |             0 |               0 | R4c_opusG1_dots_hocr_anchor |
| hocr_no_target | Butler |              12 |      0.333 |                    1     |            0     |           0.333 |             8 |               0 | R4c_opusG1_dots_hocr_anchor |
| hocr_no_target | Reeve  |               5 |      1     |                    0.6   |            0     |           0.6   |             0 |               0 | R4c_opusG1_dots_hocr_anchor |
| damaged_legacy | Butler |              48 |      0.604 |                    0.828 |            0.138 |           0.5   |            18 |               1 | R4c_opusG1_dots_hocr_anchor |
| damaged_legacy | Reeve  |              71 |      0.887 |                    0.968 |            0     |           0.859 |             8 |               0 | R4c_opusG1_dots_hocr_anchor |

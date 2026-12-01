# Level 3 sensitivity checks (exploratory; rules written after the main scores were seen)

(a) ink-tightened gold boxes: median area 0.93 of the drawn box (10th–90th percentile 0.89–0.96); (b) 10 mentions drawn as more than one box left out.

## Grounded value F1

| route                           |   ('(a) ink-tightened', 'Butler') |   ('(a) ink-tightened', 'Reeve') |   ('(b) no multi-line values', 'Butler') |   ('(b) no multi-line values', 'Reeve') |   ('as drawn', 'Butler') |   ('as drawn', 'Reeve') |
|:--------------------------------|----------------------------------:|---------------------------------:|-----------------------------------------:|----------------------------------------:|-------------------------:|------------------------:|
| R1_opus_V3_image                |                             0.582 |                            0.237 |                                    0.616 |                                   0.251 |                    0.604 |                   0.247 |
| R2_ocria_text_ocria_attention   |                             0.431 |                            0.196 |                                    0.374 |                                   0.166 |                    0.394 |                   0.164 |
| R2c_opusG1_dots_ocria_attention |                             0.432 |                            0.201 |                                    0.375 |                                   0.171 |                    0.396 |                   0.168 |
| R3_ocria_text_nano_anchor       |                             0.599 |                            0.458 |                                    0.718 |                                   0.57  |                    0.715 |                   0.561 |
| R3c_opusG1_dots_nano_anchor     |                             0.63  |                            0.486 |                                    0.743 |                                   0.6   |                    0.74  |                   0.589 |
| R4c_opusG1_dots_hocr_anchor     |                             0.733 |                            0.874 |                                    0.72  |                                   0.871 |                    0.733 |                   0.874 |

## Strict hit among boxed (value-correct predictions, both books)

| route                           |   (a) ink-tightened |   (b) no multi-line values |   as drawn |
|:--------------------------------|--------------------:|---------------------------:|-----------:|
| R1_opus_V3_image                |               0.382 |                      0.402 |      0.397 |
| R2_ocria_text_ocria_attention   |               0.315 |                      0.269 |      0.277 |
| R2c_opusG1_dots_ocria_attention |               0.302 |                      0.259 |      0.266 |
| R3_ocria_text_nano_anchor       |               0.59  |                      0.721 |      0.715 |
| R3c_opusG1_dots_nano_anchor     |               0.596 |                      0.719 |      0.712 |
| R4c_opusG1_dots_hocr_anchor     |               0.963 |                      0.962 |      0.963 |

# GBIF look-ups for OCR readings of taxon names

`gbif_responses.jsonl` holds the raw responses of the GBIF `species/match` endpoint (name-only look-up in
the GBIF Backbone Taxonomy) for the gold strings and OCR readings of the taxon-name mentions that four
OCR versions lose on the Butler test pages. One JSON line per distinct query string, with the time it was
fetched (2026-12-24). Written and read by `../../scripts/name_resolution.py`; once this file exists the
script needs no network.

Only taxon-name strings were sent to the service. A GBIF match is a signal, not proof of identity, and the
backbone changes over time, so a later look-up may differ. Licence of the backbone data: GBIF publishes it
under CC BY 4.0 according to its own pages; this was not re-checked here.

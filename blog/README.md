# Can an LLM write an image file?

Open [index.html](index.html) in a browser after downloading or cloning the
repository. The article, prompts, data, previews, downloads, pixel inspectors
and English captions work offline. The reference links go to external sites.

Select a picture to copy its enlarged PNG or download it with a matching
English caption. Use **Share camera** under the row inspector. **Share**
in the header opens the article cover. Clipboard access and native file sharing
depend on browser permissions and device support. No upload is automatic.

## Rebuild

From the repository root, install the core dependency and run

```sh
python blog/build.py
git diff --exit-code -- blog/index.html blog/measurements.csv
```

The builder uses Python assertions. Keep them enabled. The checked-in cover
is reused so fonts do not affect this build.

Optional browser checks need the packages in `requirements-dev.txt` and
Chromium. The test suite uses an installed Chromium or the browser installed
by Playwright.

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python blog/test.py
python blog/test_sharing.py
```

The tests run offline with a separate browser profile. They check 16 viewport
widths, 24 scene records, keyboard and touch behavior, a real clipboard
round trip, denied permissions, a simulated share sheet and all 35 enlarged
PNGs. Add `--zip share-kit.zip` to the last command to export the verified
files and captions. To typeset the cover again, run `python blog/cover.py`
before building. Font substitutions can change the cover.

## Further reading

The article links to [Encode Bench](https://arvidsu.github.io/encode_bench/)
and other related work. All tables and downloads use the Native64 archive.

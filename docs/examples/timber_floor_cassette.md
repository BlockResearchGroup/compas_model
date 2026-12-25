# Check bearing in a timber floor cassette

Assemble a timber floor cassette from repeated joists, rim beams, and two
sheathing panels. Check the bearing area of each panel on the joist below
their shared seam and confirm that the panels have a gap between them.

![Timber floor cassette in COMPAS Desktop, with an outlined sheathing panel exposing the framing and the red bearing strip below the joint](../assets/examples/timber-floor-cassette/timber-floor-cassette.png)

Download the [script](../assets/examples/timber-floor-cassette/timber_floor_cassette.py),
install the [Desktop extra](../installation.md#desktop-viewer), and run
`python timber_floor_cassette.py`. Add `--no-viewer` to run the geometry checks
headlessly.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/timber-floor-cassette/timber_floor_cassette.py"
```
<!-- fmt:on -->

The joists share a beam definition and the panels share a plate definition.
The 3 mm seam sits over the centre joist. Each panel bears on a 21 mm strip
along the 2,310 mm joist, yielding 48,510 mm² of computed contact per panel.
The red region shows the bearing strip under the outlined panel.

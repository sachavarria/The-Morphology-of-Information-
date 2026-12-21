# Four ways to read a network

A strict feedforward motif has A → B, B → C and A → C with no reverse links among them. Try tracing one in the field. The same three nodes light up beside it, even if every connection between them has disappeared.

| Included sample | Nodes | Edges | Strict motifs | One rewired control |
| --- | ---: | ---: | ---: | ---: |
| Mathlib | 328 | 456 | 7 | 4 |
| Gene regulation | 80 | 317 | 50 | 118 |
| Neuropeptide signaling | 110 | 544 | 324 | 568 |
| Mississippi | 249 | 248 | 0 | 0 |

The two biological samples have fewer motifs than their individual controls. These descriptive comparisons depend on thresholds, sampling and the shuffle. They cannot establish statistical depletion or reproduce the earlier E. coli and chemical synapse experiments. The Mississippi model cannot contain a motif because each section has just one successor.

## Sources and reuse

The following three network datasets carry [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the credits, source links, license and description of changes with reused extracts.

- Luiz Fernando, [Mathlib4 Theorem Dependency Graph (LeanDojo Benchmark 4, v10)](https://doi.org/10.5281/zenodo.19837332) · [rights record](https://api.datacite.org/dois/10.5281/zenodo.19837332). The existing sample, layouts and order-constrained control remain unchanged. See Experiment 003 for its selection procedure.
- Joe Harman and Marella de Bruijn, [A gene regulatory network of the endothelial-to-hematopoietic transition](https://doi.org/10.6084/m9.figshare.22905005.v1) · [rights record](https://api.datacite.org/dois/10.6084/m9.figshare.22905005.v1). In GRN_edges keep directed links between regulators with absolute RNA correlation ≥ 0.8. The source model supplies direction. Correlation alone cannot establish it.
- Lidia Ripoll-Sánchez, [C.elegans neuropeptide connectome aggregate networks](https://doi.org/10.6084/m9.figshare.24187113.v2) · [rights record](https://api.datacite.org/dois/10.6084/m9.figshare.24187113.v2). Use the short-range model at 500 nM EC50 and CeNGEN threshold 4. Interpret rows as sources and columns as targets. Keep matrix values ≥ 9.

Both new biological samples omit weights, signs, self-links and duplicate edges and select the largest weakly connected component. The cutoffs are display choices. Both networks represent models.

**Made with Natural Earth** · [public domain](https://www.naturalearthdata.com/about/terms-of-use/). The Mississippi study joins exact shared vertices from 1:10m river and lake centerlines. Breadth-first traversal from the chosen outlet near 89.414° W, 28.928° N resolves cycles. Split at branches and every 16 segments. Each node represents a section except the outlet point. The model routes toward the outlet and projects at 38° N. This is an incomplete cartographic tree with inferred direction. It cannot stand in for measured watershed routing or the HydroRIVERS depth experiment.

## Rebuild the three additions

Run from the repository root with Python 3.12. Save the inputs outside the repository. The script checks SHA-256 digests before rewriting the open samples block of index.html.

```sh
mkdir -p ../atlas-input
curl -fL https://ndownloader.figshare.com/files/40669709 -o ../atlas-input/genes.db
curl -fL https://ndownloader.figshare.com/files/42437121 -o ../atlas-input/neurons.csv
curl -fL https://raw.githubusercontent.com/nvkelso/natural-earth-vector/ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_10m_rivers_lake_centerlines.geojson -o ../atlas-input/rivers.json
python -m pip install networkx==3.7 numpy==2.5.5 scipy==1.18.1
python build_studies.py ../atlas-input
```

Each new pair uses seed 7301 and 20 attempted target swaps per edge. Reject shared endpoints, duplicate edges and weak disconnection. The builder verifies each node’s in-degree and out-degree. It preserves neither reciprocity in general nor geographic plausibility. The controls are illustrative. Spring and spectral layouts use undirected adjacency. Layers use the directed graph of strongly connected components. Spectral axes may differ across linear algebra libraries.

The CSV records directed edges for source and control. The last two columns indicate participation in at least one strict motif and whether an alternate path exists in an acyclic graph. A blank redundancy value means the graph has cycles. JSON stores zero-based endpoints, the same flags, labels, layouts and counts. Only the source Mississippi graph includes channel geometry.

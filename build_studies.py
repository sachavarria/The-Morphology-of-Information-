"""Rebuild the three open studies in index.html. See STUDIES.md for inputs."""
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import sqlite3
import sys

import networkx as nx
import numpy as np


def biology(folder):
    with sqlite3.connect((folder / 'genes.db').as_uri() + '?mode=ro', uri=True) as db:
        genes = nx.DiGraph(db.execute("""
            SELECT DISTINCT "from", "to" FROM GRN_edges
            WHERE "from" != "to" AND abs(RNA_correlation) >= 0.8
              AND "to" IN (SELECT "from" FROM GRN_edges)
            ORDER BY 1, 2
        """).fetchall())
    with (folder / 'neurons.csv').open() as f:
        header, *rows = csv.reader(f)
    assert header[1:] == [r[0] for r in rows]
    neural = nx.DiGraph((a, b) for a, *values in rows
                        for b, w in zip(header[1:], values) if a != b and int(w) >= 9)
    for graph in (genes, neural):
        yield graph.subgraph(max(nx.weakly_connected_components(graph), key=len)).copy()


def rivers(folder):
    # Natural Earth supplies lines, not hydrologic routing.
    raw = nx.Graph()
    for f in json.loads((folder / 'rivers.json').read_text())['features']:
        geo = f['geometry']
        lines = geo['coordinates']
        for line in lines if geo['type'] == 'MultiLineString' else [lines]:
            nx.add_path(raw, map(tuple, line), name=f['properties']['name'])
    outlet = (-89.413564, 28.928331)
    tree = nx.bfs_tree(raw, outlet, sort_neighbors=sorted)
    graph = nx.DiGraph()
    paths = {}
    # Keep confluences and subdivide long polylines.
    ends = {outlet: 'Mississippi · outlet'}
    paths[ends[outlet]] = [outlet]
    for start in tree:
        if start not in ends:
            continue
        for child in tree[start]:
            path = [start, child]
            while len(tree[child]) == 1 and len(path) < 17:
                child = next(iter(tree[child]))
                path.append(child)
            name = raw[path[-2]][child]['name'] or 'Channel'
            label = f'{name} · {len(paths):03d}'
            graph.add_edge(label, ends[start])
            ends[child] = label
            paths[label] = path
    assert sum(len(p)-1 for p in paths.values()) == tree.size()
    points = np.array(list(tree)) * [math.cos(math.radians(38)), -1]
    xy = dict(zip(tree, normalize(points)))
    return graph, {v: [xy[p] for p in path] for v, path in paths.items()}


def normalize(points):
    x = np.array(points)
    return ((2*x-x.min(0)-x.max(0))/np.ptp(x, axis=0).max()).round(6).tolist()


def control(g):
    rng = random.Random(7301)
    edges = list(g.edges)
    h = g.copy()
    for _ in range(20 * len(edges)):
        i, j = rng.sample(range(len(edges)), 2)
        (a, b), (c, d) = edges[i], edges[j]
        if len({a, b, c, d}) < 4 or h.has_edge(a, d) or h.has_edge(c, b):
            continue
        h.remove_edges_from([edges[i], edges[j]])
        h.add_edges_from([(a, d), (c, b)])
        if nx.is_weakly_connected(h):
            edges[i], edges[j] = (a, d), (c, b)
        else:
            h.remove_edges_from([(a, d), (c, b)])
            h.add_edges_from([edges[i], edges[j]])
    assert dict(g.in_degree) == dict(h.in_degree)
    assert dict(g.out_degree) == dict(h.out_degree)
    assert nx.is_weakly_connected(h) and set(h.edges) != set(g.edges)
    return h


def encode(g, paths):
    labels = sorted(g)
    graph = nx.DiGraph()
    graph.add_nodes_from(range(len(g)))
    ids = {s: i for i, s in enumerate(labels)}
    graph.add_edges_from(sorted((ids[a], ids[b]) for a, b in g.edges))
    dag = nx.is_directed_acyclic_graph(graph)
    removed = set(graph.edges) - set(nx.transitive_reduction(graph).edges) if dag else set()
    motifs, marked = 0, set()
    for a, b in graph.edges:
        for c in graph[b]:
            if c in graph[a] and a not in graph[b] and b not in graph[c] and a not in graph[c]:
                marked.update([(a, b), (b, c), (a, c)])
                motifs += 1
    condensation = nx.condensation(graph)
    levels = {}
    for layer, components in enumerate(nx.topological_generations(condensation)):
        for k in components:
            for v in condensation.nodes[k]['members']:
                levels[v] = layer
    order = sorted(graph, key=lambda v: (levels[v], -graph.degree(v), v))
    undirected = graph.to_undirected()
    spring = nx.spring_layout(undirected, seed=7301, iterations=180)
    spectral = nx.spectral_layout(undirected)
    circle = nx.circular_layout(order)
    # Fan vertices in a recurrent component's layer out horizontally.
    layer_pos = {}
    for level in sorted(set(levels.values())):
        row = [v for v in order if levels[v] == level]
        for i, v in enumerate(row):
            layer_pos[v] = [(i+0.5)/len(row), level/max(1, max(levels.values()))]
    pos = {k: normalize([layout[i] for i in graph]) for k, layout in
           [('spring', spring), ('spectral', spectral), ('circle', circle), ('layer', layer_pos)]}
    data = dict(n=len(g), m=g.size(), nodes=labels, order=order, dag=dag, motifs=motifs,
                redundant=len(removed) if dag else None, pos=pos,
                edges=[[a, b, int((a, b) in removed), int((a, b) in marked)]
                       for a, b in graph.edges])
    if paths:
        assert nx.is_tree(graph) and dag and not motifs
        data['root_index'] = next(v for v in graph if not graph[v])
        pos['geo'] = [paths[s][len(paths[s])//2] for s in labels]
    return data


def build(folder):
    for name, digest in [
        ('genes.db', 'b2397b8b7eee4d903ea9e1db65a573bbe7f640cd04c926a1ac14bcfa61013d5d'),
        ('neurons.csv', '7a9fd18305c4f145c51881ed145e09b442acd8cfda2836c0e87c1bce48c0c1a1'),
        ('rivers.json', 'bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a')]:
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected input version: {name}')
    genes, neurons = biology(folder)
    river, geometry = rivers(folder)
    pairs = {}
    for name, g in [('Gene regulation', genes), ('Nervous system', neurons), ('River drainage', river)]:
        paths = geometry if g is river else None
        source, shuffled = encode(g, paths), encode(control(g), paths)
        if paths:
            source['geometry'] = [paths[s] for s in source['nodes']]
        print(name, len(g), g.size(), source['motifs'], shuffled['motifs'])
        pairs[name] = dict(empirical=source, randomized=shuffled)
    page = Path(__file__).with_name('index.html')
    before, rest = page.read_text().split('/* open samples */')
    _, after = rest.split('/* end samples */')
    encoded = json.dumps(pairs, separators=(',', ':')).replace('<', r'\u003c')
    page.write_text(before + '/* open samples */\nObject.assign(DATA,' + encoded +
                    ');\n/* end samples */' + after)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())

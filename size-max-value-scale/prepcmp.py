import pickle

a, b = pickle.load(open("pa.pkl", "rb")), pickle.load(open("pb.pkl", "rb"))
for name, x, y in zip(["prepare_layout_data", "compute_symbol_sizes"], a, b):
    assert x.keys() == y.keys()
    diff = [k for k in x if x[k] != y[k]]
    print(name, len(x) - len(diff), "of", len(x), "bit-identical", diff[:5])

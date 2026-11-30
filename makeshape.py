import sys
import math

def tollerate(f):
    epsilon = 1e-10
    def g(x):
        y = f(x)
        if abs(y) < epsilon:
            return 0
        return y
    return g

cos = tollerate(math.cos)
sin = tollerate(math.sin)

def polygon(n, start=0, y=0.0):
    pts = []
    for k in range(0, n):
        theta = k * 2 * math.pi/n
        pts.append([cos(theta), y, sin(theta)])
    return pts

def make_n_prism(N, comment=""):
    obj = {"vertices" : [], "normal" : [], "textures" : [], "faces" : []}
    obj["vertices"] += polygon(N)
    obj["vertices"] += polygon(N, N, 1.0)

    obj["faces"].append(list(range(1,N+1)))
    obj["faces"].append(list(reversed(range(N+1,2*N+1))))

    # walls
    for k in range(1, N+1):
        v1 = k
        v2 = k % N + 1
        v3 = v2 + N
        v4 = v1 + N
        obj["faces"].append([v1, v2, v3, v4])
    return obj, comment

def print_obj(obj, comment=""):
    print(comment)
    print("# vertices")
    for v in obj["vertices"]:
        print(f"v {float(v[0])} {float(v[1])} {float(v[2])}")
    print("# faces")
    for f in obj["faces"]:
        print("f ", end="")
        for v in f:
            print(str(v) + " ", end="")
        print()

assert(len(sys.argv)==2)
N = int(sys.argv[1])
comment = f"# {N}-prism"
print_obj(*make_n_prism(N, comment))

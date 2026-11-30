
import math
import numpy as np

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

class obj:
    def __init__(self, v, n, t, f, name=None):
        self.v = np.asarray(v, dtype=float)
        self.n = np.asarray(n, dtype=float)
        self.t = np.asarray(t, dtype=float)
        self.f = f
        self.name = name

    @staticmethod
    def from_file(filename, name=None):
        v = []
        n = []
        t = []
        f = []
        with open(filename, 'r') as file:
            for line in file:
                if line.startswith('v '):
                    v.append(list(map(float, line.strip().split()[1:])))
                elif line.startswith('vn '):
                    n.append(list(map(float, line.strip().split()[1:])))
                elif line.startswith('vt '):
                    t.append(list(map(float, line.strip().split()[1:])))
                elif line.startswith('f '):
                    f.append([int(vert.split('/')[0]) for vert in line.strip().split()[1:]])
        return obj(v, n, t, f, name=name)

    def to_string(self, filename):
        lines = []
        if self.name is not None:
            lines.append("# " + self.name)
        for vert in self.v:
            lines.append('v ' + ' '.join(map(str, vert)))
        for norm in self.n:
            lines.append('vn ' + ' '.join(map(str, norm)))
        for tex in self.t:
            lines.append('vt ' + ' '.join(map(str, tex)))
        for face in self.f:
            face_str = ' '.join(['/'.join(map(str, vert)) for vert in face])
            lines.append('f ' + face_str)
        return '\n'.join(lines)

    def to_file(self, filename):
        with open(filename, 'w') as file:
            file.write(self.to_string(filename))

    def make_prism(self, N):
        def polygon(n, start=0, y=0.0):
            pts = []
            for k in range(0, n):
                theta = k * 2 * math.pi/n
                pts.append([cos(theta), y, sin(theta)])
            return pts

        verts = np.array(polygon(N) + polygon(N, N, 1.0))
        faces = [
            list(range(1,N+1)),
            list(reversed(range(N+1,2*N+1)))
        ]

        # walls
        for k in range(1, N+1):
            v1 = k
            v2 = k % N + 1
            v3 = v2 + N
            v4 = v1 + N
            faces.append([v1, v2, v3, v4])
        return obj(verts, [], [], faces), f"{N}-sided prism"

    def edge_indices(self):
        edge_set = set()
        for face in self.f:
            for i in range(len(face)):
                v1 = face[i]
                v2 = face[(i + 1) % len(face)]
                edge = tuple(sorted((v1, v2)))
                edge_set.add(edge)
        return edge_set

    def edges(self):
        return [(self.v[start-1], self.v[end-1]) for start, end in self.edge_indices()]

    def shift_vertices(self, shift):
        self.v = [vert + shift for vert in self.v]
    
    def apply_matrix(self, M):
        result = []
        for vert in self.v:
            homogeneous = np.append(vert, 1)  # Convert to 4D: [x, y, z, 1]
            transformed = M @ homogeneous    # Apply 4x4 matrix
            result.append(transformed[:3])    # Extract 3D part
        self.v = result

    def rotate_y(self, angle):
        c, s = math.cos(angle), math.sin(angle)
        R = np.array([
            [c, 0, s, 0],
            [0, 1, 0, 0],
            [-s, 0, c, 0],
            [0, 0, 0, 1]
        ])
        self.apply_matrix(R)

#o = obj.from_file("pentprism.obj")
#o.shift_vertices(np.array([0, 0, -3]))
#print(o.edge_indices())
# print(o.edges())

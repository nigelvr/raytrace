import math
import random
import numpy as np

from PIL import Image
from obj import obj

SAMPLES_PER_PIXEL = 1
GROUND_HEIGHT = -0.5
EDGE_RADIUS = 0.04


class Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z

    def __add__(self, other):
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar):
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __str__(self):
        return f"Vec3({self.x}, {self.y}, {self.z})"

    __rmul__ = __mul__

    def __truediv__(self, scalar):
        return Vec3(self.x / scalar, self.y / scalar, self.z / scalar)

    def dot(self, other):
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other):
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )

    def length_squared(self):
        return self.dot(self)

    def length(self):
        return math.sqrt(self.length_squared())

    def unit_vector(self):
        return self / self.length()

def get_edges(geom):
    edges = []
    for start_idx, end_idx in geom.edge_indices():
        start_vert = geom.v[start_idx - 1]
        end_vert = geom.v[end_idx - 1]
        edges.append((Vec3(*start_vert), Vec3(*end_vert)))
    return edges

LIGHT_POSITION = Vec3(-3, 5, -2)

class Ray:
    __slots__ = ("origin", "direction")

    def __init__(self, origin, direction):
        self.origin = origin
        self.direction = direction

    def at(self, t):
        return self.origin + t * self.direction

def shade(point, normal, base_color):
    to_light = LIGHT_POSITION - point
    light_distance = to_light.length()
    light_direction = to_light / light_distance
    diffuse = max(0.0, normal.dot(light_direction))
    illumination = 0.12 + 0.88 * diffuse
    return illumination * base_color

def ray_near_edge(ray, start, end, max_t):
    '''
    See notes.txt for the strategy
    '''
    if end == start:
        t = max(0.0, ray.direction.dot(start - ray.origin) / ray.direction.length_squared())
        return (ray.at(t) - start).length_squared() <= EDGE_RADIUS ** 2
    
    edge = end - start
    a = ray.direction.length_squared()
    b = ray.direction.dot(edge)
    c = edge.length_squared()
    d = ray.direction.dot(ray.origin - start)
    e = edge.dot(ray.origin - start)
    u = (a * e - b * d) / (a * c - b * b) if (a * c - b * b) != 0 else 0.0
    t = (b * u - d) / a if a != 0 else 0.0
    
    u = max(0.0, min(1.0, u))
    t = max(0.0, min(max_t, t))
    u = max(0.0, min(1.0, (b * t + e) / c))

    return (ray.at(t) - (start + u * edge)).length_squared() <= EDGE_RADIUS ** 2

def face_normal(faceidx, geom):
    face = geom.f[faceidx]
    v0 = Vec3(*geom.v[face[0] - 1])
    v1 = Vec3(*geom.v[face[1] - 1])
    v2 = Vec3(*geom.v[face[2] - 1])
    return (v1 - v0).cross(v2 - v0).unit_vector()

def ray_intersects_face(ray, faceidx, geom):
    face = geom.f[faceidx]
    normal = face_normal(faceidx, geom)
    edges = []
    for k in face:
        v0 = Vec3(*geom.v[k - 1])
        v1 = Vec3(*geom.v[face[(face.index(k) + 1) % len(face)] - 1])
        edges.append((v0, v1))
    edge_cross = []
    for e in edges:
        edge_cross.append(normal.cross(e[1] - e[0]))

    t = normal.dot(edges[0][0] - ray.origin) / normal.dot(ray.direction) if normal.dot(ray.direction) != 0 else 0.0
    if t < 0:
        return False
    P = ray.at(t)
    for edge, h in zip(edges, edge_cross):
        if h.dot(P - edge[0]) < 0:
            return False
    return True

def ray_color(ray, geom):
    edges = get_edges(geom)
    max_t = math.inf

    if any(ray_intersects_face(ray, faceidx, geom) for faceidx in range(len(geom.f))):
        return Vec3(0, 0, 255)

    if any(ray_near_edge(ray, start, end, max_t) for start, end in edges):
        return Vec3(0, 0, 0)

    unit_direction = ray.direction.unit_vector()
    a = 0.5 * (unit_direction.y + 1)
    return (1.0 - a) * Vec3(1, 1, 1) + a * Vec3(0.70, 0.39, 1.0)

def display_channel(linear_color):
    return int(256 * min(0.999, math.sqrt(max(0.0, linear_color))))

class Camera:
    def __init__(self, width, height, 
                 camera_position=None,
                 camera_forward=None,
                 camera_up=None,
                 plane_distance=1.0, 
                 plane_height=2.0):
        self.width = width
        self.height = height
        
        # Camera position
        self.center = camera_position or Vec3(0.0, 0.0, 0.0)
        
        # Build orthonormal camera basis vectors
        forward = (camera_forward or Vec3(0, 0, 1)).unit_vector()
        up = (camera_up or Vec3(0, 1, 0)).unit_vector()
        
        # Recompute orthogonal basis
        right = forward.cross(up).unit_vector()
        up = right.cross(forward).unit_vector()
        
        # Image plane dimensions
        aspect_ratio = width / height
        plane_width = plane_height * aspect_ratio
        
        # Position image plane in front of camera
        plane_center = self.center + plane_distance * forward
        plane_top_left = plane_center - (right * plane_width / 2) - (up * plane_height / 2)
        
        self.pixel_du = (right * plane_width) / self.width
        self.pixel_dv = (up * plane_height) / self.height
        self.pixel00 = plane_top_left + (self.pixel_du + self.pixel_dv) / 2

    def cast(self, x, y):
        pixel = (self.pixel00
                 + (x + random.uniform(-0.5, 0.5)) * self.pixel_du
                 + (y + random.uniform(-0.5, 0.5)) * self.pixel_dv)
        return Ray(self.center, pixel - self.center)

    def render(self, geom, samples=SAMPLES_PER_PIXEL):
        pixels = bytearray()
        for y in range(self.height):
            for x in range(self.width):
                color = Vec3(0, 0, 0)
                for _ in range(samples):
                    color = color + ray_color(self.cast(x, y), geom)
                color = color / samples
                pixels.extend((display_channel(color.x), display_channel(color.y),
                               display_channel(color.z)))
        return pixels

def save_bmp(filename, width, height, pixels):
    """Write top-down RGB pixels as an uncompressed 24-bit BMP."""
    Image.frombytes("RGB", (width, height), bytes(pixels)).save(filename, format="BMP")

if __name__ == "__main__":
    geom = obj.from_file("pentprism.obj")
    shift = np.array([0, 0, -3])
    geom.shift_vertices(shift)

    camera = Camera(256,256, camera_forward=Vec3(0, 0, -1))
    pixels = camera.render(geom)
    save_bmp(f"out.bmp", camera.width, camera.height, pixels)
    '''
    Orbit mode
    num_frames = 50
    for frame in range(num_frames):
        print(frame)
        angle = (frame / num_frames) * 2 * math.pi
        
        geom.shift_vertices(-shift)          # Shift back to origin
        geom.rotate_y(angle)                 # Rotate around origin
        geom.shift_vertices(shift)           # Shift back to camera
        
        pixels = camera.render(geom)
        save_bmp(f"data/frame_{frame:03d}.bmp", camera.width, camera.height, pixels)
    '''
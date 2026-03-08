import epg
from functools import lru_cache

@lru_cache(64)
def get_image_with_edge(path):
    surface = epg.get_image(path)
    edge_surf = epg.transform.laplacian(surface)
    result = surface.copy()
    result.lock()

    for x in range(edge_surf.width):
        for y in range(edge_surf.height):
            color = edge_surf.get_at((x, y))
            if color.a > 0:
                result.set_at((x, y), (255, 255, 255, 255))

    result.unlock()
    return result

smooth_interp = lambda *args: epg.math.mix(*args, key=epg.math.smoothstep)
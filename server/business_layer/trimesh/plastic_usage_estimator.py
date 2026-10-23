import os
import time
import traceback
from pathlib import Path
import numpy as np
import cadquery as cq
import joblib
import trimesh
from OCP.OCP.BRepBndLib import BRepBndLib
from stl import mesh
import numpy as np

from OCP.OCP.BRepBndLib import BRepBndLib
from stl import mesh
import numpy as np



ROOT_DIR = Path(__file__).parent


def extract_3mf_info(filepath):
    """
    Extract bounding box / topology / volume / surface area / centroid info
    from a .3mf file, analogous to extract_step_info() but for mesh geometry
    instead of BREP solids.

    3MF stores triangle meshes (not solids/shells/faces/edges like STEP), so
    "topology" here means vertex/triangle/object counts instead. Volume,
    surface area and centroid are computed directly from the triangle mesh
    (assumes closed, consistently-wound meshes, as required by the 3MF spec).
    """
    import zipfile
    import xml.etree.ElementTree as ET
    import numpy as np

    NS = {
        "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
        "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
    }
    PATH_ATTR = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"

    def get_path_attr(el):
        # Production-extension objects can live in separate .model parts,
        # referenced either as a namespaced p:path or (some tools) a bare "path".
        return el.get(PATH_ATTR) or el.get("path")

    def normalize_part_path(path, base="3D/3dmodel.model"):
        if path is None:
            return base
        return path[1:] if path.startswith("/") else path

    def parse_transform(s):
        """3MF transform: 12 space-separated numbers -> 3x3 linear part (rows)
        + translation. Applied as: p' = p @ R + t."""
        if not s:
            return np.eye(3), np.zeros(3)
        vals = [float(v) for v in s.split()]
        if len(vals) != 12:
            raise ValueError(f"Invalid 3MF transform: {s!r}")
        a, b, c, d, e, f, g, h, i, j, k, l = vals
        R = np.array([[a, b, c], [d, e, f], [g, h, i]])
        t = np.array([j, k, l])
        return R, t

    def compose(R1, t1, R2, t2):
        """Compose transforms so that applying the result equals applying
        (R1, t1) first, then (R2, t2): p' = (p @ R1 + t1) @ R2 + t2."""
        return R1 @ R2, t1 @ R2 + t2

    root_part = "3D/3dmodel.model"

    def load_model(z, part_path):
        with z.open(part_path) as f:
            return ET.parse(f).getroot()

    def index_objects(root_el):
        """Index all <object> elements of one .model part by id."""
        objs = {}
        for obj in root_el.findall(".//m:resources/m:object", NS):
            obj_id = obj.get("id")
            mesh_el = obj.find("m:mesh", NS)
            vertices = None
            triangles = None
            if mesh_el is not None:
                vertices = np.array(
                    [
                        (float(v.get("x")), float(v.get("y")), float(v.get("z")))
                        for v in mesh_el.findall("m:vertices/m:vertex", NS)
                    ],
                    dtype=float,
                )
                triangles = np.array(
                    [
                        (int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
                        for t in mesh_el.findall("m:triangles/m:triangle", NS)
                    ],
                    dtype=int,
                )

            components = [
                (
                    c.get("objectid"),
                    normalize_part_path(get_path_attr(c)) if get_path_attr(c) else None,
                    parse_transform(c.get("transform")),
                )
                for c in obj.findall("m:components/m:component", NS)
            ]

            objs[obj_id] = {
                "vertices": vertices,
                "triangles": triangles,
                "components": components,
            }
        return objs

    with zipfile.ZipFile(filepath, "r") as z:
        names = set(z.namelist())
        if root_part not in names:
            candidates = [n for n in names if n.lower().endswith(".model")]
            if not candidates:
                raise ValueError(f"No 3D model part found in 3MF file: {filepath}")
            root_part = candidates[0]

        root = load_model(z, root_part)
        build_items = root.findall("m:build/m:item", NS)

        # Lazily load and index every referenced .model part (production
        # extension can split objects across multiple files under 3D/Objects/).
        models = {root_part: index_objects(root)}

        def get_model_objects(part_path):
            if part_path not in models:
                if part_path not in names:
                    raise ValueError(f"Referenced 3MF part not found in archive: {part_path}")
                models[part_path] = index_objects(load_model(z, part_path))
            return models[part_path]

        def resolve_object(part_path, obj_id, R, t, seen):
            """Recursively resolve an object (mesh and/or nested components,
            possibly in other .model parts) into a flat list of
            (world_vertices, triangles) pairs."""
            key = (part_path, obj_id)
            if key in seen:
                raise ValueError(f"Circular component reference at object {obj_id}")
            seen = seen | {key}

            obj = get_model_objects(part_path).get(obj_id)
            if obj is None:
                raise ValueError(
                    f"Referenced object id {obj_id} not found in part {part_path}"
                )

            parts = []
            if obj["vertices"] is not None and len(obj["vertices"]) > 0:
                world_verts = obj["vertices"] @ R + t
                parts.append((world_verts, obj["triangles"]))

            for comp_id, comp_path, (cR, ct) in obj["components"]:
                target_part = comp_path if comp_path is not None else part_path
                R2, t2 = compose(cR, ct, R, t)
                parts.extend(resolve_object(target_part, comp_id, R2, t2, seen))

            return parts

        # Walk the <build> items (top-level placed objects) to get world-space geometry
        all_parts = []
        if build_items:
            for item in build_items:
                obj_id = item.get("objectid")
                item_path = get_path_attr(item)
                target_part = normalize_part_path(item_path) if item_path else root_part
                R, t = parse_transform(item.get("transform"))
                all_parts.extend(resolve_object(target_part, obj_id, R, t, set()))
        else:
            # No build section (unusual) - just use every top-level object as-is
            for obj_id in models[root_part]:
                all_parts.extend(
                    resolve_object(root_part, obj_id, np.eye(3), np.zeros(3), set())
                )

    if not all_parts:
        raise ValueError("3MF file contains no mesh geometry")

    n_objects = len(build_items) if build_items else len(models[root_part])

    total_vertices = 0
    total_triangles = 0
    total_volume = 0.0
    total_area = 0.0
    weighted_centroid = np.zeros(3)
    global_min = np.full(3, np.inf)
    global_max = np.full(3, -np.inf)

    for verts, tris in all_parts:
        total_vertices += len(verts)
        total_triangles += len(tris)

        global_min = np.minimum(global_min, verts.min(axis=0))
        global_max = np.maximum(global_max, verts.max(axis=0))

        if len(tris) == 0:
            continue

        v0 = verts[tris[:, 0]]
        v1 = verts[tris[:, 1]]
        v2 = verts[tris[:, 2]]

        # Surface area: sum of triangle areas
        cross = np.cross(v1 - v0, v2 - v0)
        tri_areas = 0.5 * np.linalg.norm(cross, axis=1)
        total_area += tri_areas.sum()

        # Volume + centroid via the divergence theorem, decomposing the mesh
        # into signed tetrahedra (origin, v0, v1, v2)
        tet_vols = np.einsum("ij,ij->i", v0, np.cross(v1, v2)) / 6.0
        tet_centroids = (v0 + v1 + v2) / 4.0  # tetrahedron centroid (incl. origin)

        total_volume += tet_vols.sum()
        weighted_centroid += (tet_vols[:, None] * tet_centroids).sum(axis=0)

    centroid = weighted_centroid / total_volume if total_volume != 0 else np.array([np.nan] * 3)
    xmin, ymin, zmin = global_min
    xmax, ymax, zmax = global_max

    return {
        "min_x": xmin,
        "min_y": ymin,
        "min_z": zmin,
        "max_x": xmax,
        "max_y": ymax,
        "max_z": zmax,
        "size_x": xmax - xmin,
        "size_y": ymax - ymin,
        "size_z": zmax - zmin,
        "objects": n_objects,
        "triangles": total_triangles,
        "vertices": total_vertices,
        "volume": total_volume,
        "surface_area": total_area,
        "centroid_x": centroid[0],
        "centroid_y": centroid[1],
        "centroid_z": centroid[2],
    }


def extract_step_info(filepath):
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_ReturnStatus
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import (
        TopAbs_SOLID,
        TopAbs_SHELL,
        TopAbs_FACE,
        TopAbs_EDGE,
        TopAbs_VERTEX,
    )
    from OCP.Bnd import Bnd_Box
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    # Read STEP
    reader = STEPControl_Reader()

    status = reader.ReadFile(filepath)

    if status != IFSelect_ReturnStatus.IFSelect_RetDone:
        raise ValueError(f"Failed to read STEP file: {filepath}")

    reader.TransferRoots()
    shape = reader.OneShape()

    if shape.IsNull():
        raise ValueError("STEP file contains no geometry")

    # Bounding box
    bbox = Bnd_Box()
    BRepBndLib.Add_s(shape, bbox)

    xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()

    # Count topology
    def count(shape_type):
        explorer = TopExp_Explorer(shape, shape_type)
        result = 0

        while explorer.More():
            result += 1
            explorer.Next()

        return result

    topology = {
        "solids": count(TopAbs_SOLID),
        "shells": count(TopAbs_SHELL),
        "faces": count(TopAbs_FACE),
        "edges": count(TopAbs_EDGE),
        "vertices": count(TopAbs_VERTEX),
    }

    # Volume
    volume_props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, volume_props)

    # Surface area
    area_props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, area_props)

    center = volume_props.CentreOfMass()

    return {
        "min_x": xmin,
        "min_y": ymin,
        "min_z": zmin,
        "max_x": xmax,
        "max_y": ymax,
        "max_z": zmax,
        "size_x": xmax - xmin,
        "size_y": ymax - ymin,
        "size_z": zmax - zmin,
        "vertices": topology.get("vertices"),
        "volume": volume_props.Mass(),
        "surface_area": area_props.Mass(),
        "centroid_x": center.X(),
        "centroid_y":center.Y(),
        "centroid_z":center.Z(),
    }


def extract_stl_info(filepath):
    m = mesh.Mesh.from_file(filepath)

    # All vertices
    vertices = m.vectors.reshape(-1, 3)

    # Bounding box
    min_xyz = vertices.min(axis=0)
    max_xyz = vertices.max(axis=0)
    size = max_xyz - min_xyz

    # Surface area
    surface_area = np.sum(m.areas)

    # Signed volume and centroid
    cross = np.cross(m.vectors[:, 1], m.vectors[:, 2])
    signed_volume = np.sum(
        np.einsum("ij,ij->i", m.vectors[:, 0], cross)
    ) / 6.0

    volume = abs(signed_volume)

    # Centroid approximation from tetrahedra formed with origin
    tetra_centers = np.mean(m.vectors, axis=1)
    tetra_volumes = np.einsum(
        "ij,ij->i", m.vectors[:, 0], cross
    ) / 6.0

    if abs(signed_volume) > 1e-12:
        centroid = (
            np.sum(tetra_centers * tetra_volumes[:, None], axis=0)
            / signed_volume
        )
    else:
        centroid = np.mean(vertices, axis=0)

    # Unique vertices
    unique_vertices = np.unique(
        vertices.round(decimals=9), axis=0
    )

    return {
        "min_x": float(tuple(min_xyz)[0]),
        "min_y": float(tuple(min_xyz)[1]),
        "min_z": float(tuple(min_xyz)[2]),
        "max_x": float(tuple(max_xyz)[0]),
        "max_y": float(tuple(max_xyz)[1]),
        "max_z": float(tuple(max_xyz)[2]),
        "size_x": float(tuple(size)[0]),
        "size_y": float(tuple(size)[1]),
        "size_z": float(tuple(size)[2]),
        "vertices": len(unique_vertices),
        "surface_area": float(surface_area),
        "volume": float(volume),
        "centroid_x": float(tuple(centroid)[0]),
        "centroid_y": float(tuple(centroid)[1]),
        "centroid_z": float(tuple(centroid)[2]),
    }


class PlasticUsageEstimator:
    INSTANCE = None

    def __init__(self):
        model_path = os.path.join(ROOT_DIR, "decision_tree_plastic.joblib")
        self.model = joblib.load(model_path)

    @classmethod
    def get_instance(cls):
        if cls.INSTANCE is None:
            cls.INSTANCE = PlasticUsageEstimator()
        return cls.INSTANCE

    def estimate_plastic_grams(self, mesh_path: str) -> float:
        file_size = os.path.getsize(mesh_path)
        file_extension = mesh_path[mesh_path.rfind(".") + 1:]
        file_extension = self.__extensin2num(file_extension)

        if file_extension in {0, 1}:
            model_data = extract_step_info(mesh_path)
        elif file_extension in {2}:
            model_data = extract_3mf_info(mesh_path)
        else:
            model_data = extract_stl_info(mesh_path)

        mesh_grams_approx = (model_data["volume"] / 1000) * 1.1
        dt = np.array([model_data["volume"],
                       file_size,
                       file_extension,
                       model_data["min_x"],
                       model_data["min_y"],
                       model_data["min_z"],
                       model_data["max_x"],
                       model_data["max_y"],
                       model_data["max_z"],
                       model_data["size_x"],
                       model_data["size_y"],
                       model_data["size_z"],
                       model_data["vertices"],
                       model_data["surface_area"],
                       model_data["centroid_x"],
                       model_data["centroid_y"],
                       model_data["centroid_z"],
                       mesh_grams_approx
                       ])
        return self.model.predict([dt])[0]

    def __extensin2num(self, file_extension: str):
        if file_extension.lower() == 'stp':
            return 0
        elif file_extension.lower() == 'step':
            return 1
        elif file_extension.lower() == '3mf':
            return 2
        else:
            return 3

    def estimate_plastic_grams_old(self, mesh_path: str) -> float:
        file_extension = mesh_path[mesh_path.rfind(".") + 1:]
        start = time.time()
        if file_extension.lower() not in ["stp", "stp3", "step"]:
            mesh = trimesh.load(mesh_path)
            grams_solid = (mesh.volume / 1000) * 1.1
        else:
            shape = cq.importers.importStep(mesh_path)
            volume_mm3 = shape.val().Volume()
            grams_solid = ((volume_mm3 / 1000) * 1.1)

        print(f"{type(self).__name__}: took {time.time() - start}s to estimate required plastic")
        return grams_solid

    def __estimate_volume(self, mesh_path: str) -> float:
        file_extension = mesh_path[mesh_path.rfind(".") + 1:]
        if file_extension.lower() not in ["stp", "stp3", "step"]:
            mesh = trimesh.load(mesh_path)
            return mesh.volume / 1000

        shape = cq.importers.importStep(mesh_path)
        volume_mm3 = shape.val().Volume()
        return volume_mm3

if __name__ == '__main__':
    import pandas as pd
    file = "plasticflow_2026-05-01_2026-09-25.csv"
    downloads_folder = "C:\\Code\\PrintFlow\\downloads\\"

    df = pd.read_csv(filepath_or_buffer=file)
    print(df.columns)
    df.drop(labels=["Замовлена кількість", "Статус"], inplace=True, axis=1)
    df["Використано~"] = df["Використано~"].astype(float)
    plastic_etimator = PlasticUsageEstimator.get_instance()
    failed = []
    for index, row in df.iterrows():
        if row["Використано~"] < 1:
            try:
                date = row["Дедлайн"].split('-')
                for i in range(len(date)):
                    date[i] = date[i].strip()
                    if len(date[i]) <= 1:
                        date[i] = "0" + date[i]
                date_in_file_system = f"{date[2]}_{date[1]}_{date[0]}"
                file_path = os.path.join(downloads_folder, date_in_file_system, "0" + str(row["Телефон замовника"]), row["Файл"])

                grams = plastic_etimator.estimate_plastic_grams(file_path)
                df.at[index, "Використано~"] = abs(grams) * row["Надрукована кількість"]
            except:
                print(traceback.format_exc())
                failed.append(file_path)

    for f in failed:
        print(f"Failed {f}")
    df.to_csv("report_2026-06-01__2026-09-25.csv", index=False, encoding="utf-8-sig", sep=';')

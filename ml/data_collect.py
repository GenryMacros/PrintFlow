import os
import re
import subprocess
import pandas as pd
import psutil
import cadquery as cq
import trimesh

from ml.export_data import extract_stl_info, extract_step_info


def get_drives():
    """Return all mounted drive letters (e.g. C:\\, D:\\)."""
    drives = []
    for partition in psutil.disk_partitions():
        if "cdrom" in partition.opts.lower():
            continue
        drives.append(partition.mountpoint)
    return drives

def estimate_plastic_grams(mesh_path: str) -> float:
    file_extension = mesh_path[mesh_path.rfind(".") + 1:]
    if file_extension.lower() not in ["stp", "stp3", "step"]:
        mesh = trimesh.load(mesh_path)
        return mesh.volume / 1000

    shape = cq.importers.importStep(mesh_path)
    volume_mm3 = shape.val().Volume()
    return volume_mm3


def tme_to_minutes(time_str):
    if 'h' in time_str:
        hours = int(re.search(r'(\d+)h', time_str).group(1) or 0)
    else:
        hours = 0

    if 'm' in time_str:
        minutes = int(re.search(r'(\d+)m', time_str).group(1) or 0)
    else:
        minutes = 0
    seconds = int(re.search(r'(\d+)s', time_str).group(1) or 0)

    return hours * 60 + minutes + seconds / 60

df = pd.DataFrame(columns=["file_name", "volume", "print_time", "file_size", "file_extension", "plastic_required",
                           "min_x", "min_y", "min_z", "max_x", "max_y", "max_z", "size_x", "size_y", "size_z", "vertices", "volume",
                           "surface_area", "centroid_x", "centroid_y", "centroid_z"])
failed = []
for drive in get_drives():
    print(f"Scanning {drive}")

    for root, dirs, files in os.walk(
            drive,
            topdown=True,
            onerror=lambda e: None,
    ):

        dirs[:] = [
            d for d in dirs
            if d not in {
                "$Recycle.Bin",
                "System Volume Information",
            }
        ]

        for filename in files:
            if filename.lower().endswith("stl") or filename.lower().endswith("stp") or filename.lower().endswith(
                "step") or filename.lower().endswith("f3d"):

                path = os.path.join(root, filename)
                file_name = path
                output_gcode = path[:path.rfind(".")] + ".gcode"
                print("Processing", path)
                command = [
                    "C:\\PrusaSlicer-2.9.4\\prusa-slicer.exe",
                    "--export-gcode", file_name,
                    '--load', "conf.ini",
                ]

                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                print(result.stdout)
                print(result.stderr)
                if result.returncode == 0:
                    try:
                        with open(output_gcode, 'r', encoding="utf-8") as f:
                            lines = f.readlines()
                            for line in lines:
                                if "filament used [mm]" in line:
                                    filament_used_cm = float(line[line.find('=') + 1:].strip())
                                    filament_used_g = filament_used_cm / 365
                                    print(filament_used_g)
                                elif "estimated printing time (normal mode)" in line:
                                    time_full_str = line[line.find('=') + 1:].strip()
                                    time_m = tme_to_minutes(time_full_str)
                                    time_scaled = time_m / 2.04
                                    print(time_scaled)
                            # filament used
                            # 2.04
                        file_extension = file_name[file_name.rfind('.') + 1:].strip().lower()
                        if file_extension in {"stl"}:
                            additional_data = extract_stl_info(path)
                        else:
                            additional_data = extract_step_info(path)

                        additional_data["file_name"]=path
                        additional_data["print_time"]= time_scaled
                        additional_data["file_size"]= os.path.getsize(file_name)
                        additional_data["file_extension"]= file_extension
                        additional_data["plastic_required"]= filament_used_g

                        df.loc[len(df)] = additional_data
                        df.to_csv("data.csv", index=False)
                        os.remove(output_gcode)
                    except Exception as e:
                        failed.append(file_name)

df.to_csv("data.csv", index=False)
with open("fail.txt", "w", encoding="utf-8") as f:
    text = ""
    for fail in failed:
        text += fail + "\n"
    f.write(text)
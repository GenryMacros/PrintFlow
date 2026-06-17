import time
import cadquery as cq


class PlasticUsageEstimator:
    INSTANCE = None

    @classmethod
    def get_instance(cls):
        if cls.INSTANCE is None:
            cls.INSTANCE = PlasticUsageEstimator()
        return cls.INSTANCE

    def estimate_plastic_grams(self, mesh_path: str) -> float:
        file_extension = mesh_path[mesh_path.rfind(".") + 1:]
        if file_extension.lower() not in ["stp", "stp3", "step"]:
            return 0

        start = time.time()

        shape = cq.importers.importStep(mesh_path)
        volume_mm3 = shape.val().Volume()
        grams_solid = ((volume_mm3 / 1000) * 1.1)

        print(f"{type(self).__name__}: took {time.time() - start}s to estimate required plastic")
        return grams_solid


if __name__ == '__main__':
    mesh = "/Users/synkovskyi/Projects/PrinterMonitoring/downloads/15_06_2026/0633281399/Veres_ant_out2.stp"
    estimator = PlasticUsageEstimator()
    estimator.estimate_plastic_grams(mesh)
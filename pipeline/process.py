from pipeline.base import PipelineStage, StageResult
from app.services.survival_service import calculate_survival_rate


class ProcessStage(PipelineStage):
    def __init__(self):
        super().__init__("Process")

    def _classify(self, rate):
        if rate >= 85:
            return "Excellent"
        if rate >= 70:
            return "Good"
        if rate >= 50:
            return "Fair"
        return "Poor"

    def _nested_rollup(self, node):
        if not isinstance(node, dict):
            return {"planted": 0, "alive": 0}
        if "planted" in node:
            return {"planted": int(node["planted"]), "alive": int(node["alive"])}
        totals = {"planted": 0, "alive": 0}
        for child in node.values():
            result = self._nested_rollup(child)
            totals["planted"] += result["planted"]
            totals["alive"] += result["alive"]
        return totals

    def run(self, records):
        self._start_timer()
        species_totals, site_totals, region_tree = {}, {}, {}
        for row in records:
            planted = int(row["planted"])
            alive = int(row["alive"])
            rate = calculate_survival_rate(alive, planted)
            row["survival_rate"] = rate
            row["status"] = self._classify(rate)
            species = row.get("species") or "Unknown"
            site = row.get("site") or "Unknown"
            for aggregate, key in ((species_totals, species), (site_totals, site)):
                bucket = aggregate.setdefault(key, {"planted": 0, "alive": 0})
                bucket["planted"] += planted
                bucket["alive"] += alive
            province = row.get("province") or "Pangasinan"
            municipality = row.get("municipality") or "Unknown"
            region_tree.setdefault(province, {}).setdefault(municipality, {}).setdefault(site, {"planted": 0, "alive": 0})
            region_tree[province][municipality][site]["planted"] += planted
            region_tree[province][municipality][site]["alive"] += alive
        rollup = self._nested_rollup(region_tree)
        self._log(f"processed {len(records)} rows; rollup={rollup}")
        return StageResult(len(records), len(records), [], "done", self._stop_timer(), records)

"""报告生成器：输出 Excel 报告（含图表）和 CSV/JSON 数据文件。"""

import json
import csv
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import RadarChart, BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"),
)
GREEN_FILL = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
YELLOW_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
RED_FILL = PatternFill(start_color="FCE4EC", end_color="FCE4EC", fill_type="solid")
OVERALL_FILL = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
CHART_START = 5


class ReportGenerator:
    """生成 LLM 评测报告（Excel + CSV + JSON）。"""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_all(self, all_results, dimension_scores, consistency=None, model_names=None):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        reports = {}
        p = self.output_dir

        xp = p / f"llm_eval_report_{ts}.xlsx"
        self._gen_excel(xp, all_results, dimension_scores, consistency, model_names)
        reports["excel"] = str(xp)

        cp = p / f"llm_eval_summary_{ts}.csv"
        self._gen_csv_summary(cp, dimension_scores)
        reports["csv"] = str(cp)

        jp = p / f"llm_eval_details_{ts}.json"
        self._gen_json(jp, all_results, dimension_scores, consistency, model_names)
        reports["json"] = str(jp)

        dp = p / f"llm_eval_details_{ts}.csv"
        self._gen_detail_csv(dp, all_results)
        reports["detail_csv"] = str(dp)
        return reports

    def _gen_excel(self, path, all_results, dim_scores, consistency, model_names):
        wb = Workbook()
        self._make_summary_sheet(wb.active, dim_scores, model_names)
        self._make_detail_sheet(wb, all_results)
        if consistency and consistency.get("groups"):
            self._make_consistency_sheet(wb, consistency)
        wb.save(str(path))

    def _make_summary_sheet(self, ws, dim_scores, model_names):
        ws.title = "评测总览"
        ws.merge_cells("A1:H1")
        c = ws["A1"]
        c.value = "LLM 多维度评测报告"
        c.font = Font(size=16, bold=True, color="1F4E79")
        c.alignment = Alignment(horizontal="center")

        ws.merge_cells("A2:H2")
        ws["A2"].value = f"生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}"
        ws["A2"].font = Font(size=10, color="666666")
        ws["A2"].alignment = Alignment(horizontal="center")

        if model_names:
            ws.merge_cells("A3:H3")
            ws["A3"].value = f"评测模型: {', '.join(model_names)}"
            ws["A3"].font = Font(size=10, color="666666")
            ws["A3"].alignment = Alignment(horizontal="center")

        headers = ["评测维度", "测试总数", "通过数", "通过率", "平均分"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=CHART_START, column=col, value=h)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center")

        row = CHART_START + 1
        total_all = passed_all = 0
        score_sum = 0.0

        for dim_name, dim_data in sorted(dim_scores.items()):
            ws.cell(row=row, column=1, value=dim_name).border = THIN_BORDER
            ws.cell(row=row, column=2, value=dim_data["total"]).border = THIN_BORDER
            ws.cell(row=row, column=2).alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=3, value=dim_data["passed"]).border = THIN_BORDER
            ws.cell(row=row, column=3).alignment = Alignment(horizontal="center")

            pr = dim_data["passed"] / dim_data["total"] * 100 if dim_data["total"] else 0
            ws.cell(row=row, column=4, value=round(pr, 1)).border = THIN_BORDER
            ws.cell(row=row, column=4).alignment = Alignment(horizontal="center")

            sc = dim_data["avg_score"]
            ws.cell(row=row, column=5, value=sc).border = THIN_BORDER
            ws.cell(row=row, column=5).alignment = Alignment(horizontal="center")

            fill = GREEN_FILL if sc >= 80 else (YELLOW_FILL if sc >= 50 else RED_FILL)
            for col in range(1, 6):
                ws.cell(row=row, column=col).fill = fill
            total_all += dim_data["total"]
            passed_all += dim_data["passed"]
            score_sum += sc * dim_data["total"]
            row += 1

        ws.cell(row=row, column=1, value="综合评分").font = Font(bold=True)
        for col in range(1, 6):
            ws.cell(row=row, column=col).border = THIN_BORDER
            ws.cell(row=row, column=col).fill = OVERALL_FILL
            ws.cell(row=row, column=col).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=2, value=total_all).font = Font(bold=True)
        ws.cell(row=row, column=3, value=passed_all).font = Font(bold=True)
        opr = passed_all / total_all * 100 if total_all else 0
        ws.cell(row=row, column=4, value=round(opr, 1)).font = Font(bold=True)
        overall_avg = round(score_sum / total_all, 1) if total_all else 0
        ws.cell(row=row, column=5, value=overall_avg).font = Font(bold=True)

        for col, w in zip("ABCDE", [16, 12, 12, 12, 12]):
            ws.column_dimensions[col].width = w

        # Radar chart
        ws.cell(row=CHART_START, column=7, value="维度").font = HEADER_FONT
        ws.cell(row=CHART_START, column=8, value="得分").font = HEADER_FONT
        scores_list = []
        rr = CHART_START + 1
        for dn, dd in sorted(dim_scores.items()):
            ws.cell(row=rr, column=7, value=dn)
            ws.cell(row=rr, column=8, value=dd["avg_score"])
            scores_list.append(dd["avg_score"])
            rr += 1

        radar = RadarChart()
        radar.type = "filled"
        radar.title = "维度得分雷达图"
        radar.y_axis.scaling.min = 0
        radar.y_axis.scaling.max = 100
        radar.style = 26
        radar.width = 18
        radar.height = 14

        dr = Reference(ws, min_col=8, min_row=CHART_START, max_row=CHART_START + len(scores_list))
        cr = Reference(ws, min_col=7, min_row=CHART_START + 1, max_row=CHART_START + len(scores_list))
        radar.add_data(dr, titles_from_data=True)
        radar.set_categories(cr)
        radar.series[0].graphicalProperties.solidFill = "4472C4"
        radar.series[0].graphicalProperties.line.solidFill = "2F5597"
        ws.add_chart(radar, "J5")

        # Bar chart
        ws.cell(row=CHART_START, column=10, value="维度").font = HEADER_FONT
        ws.cell(row=CHART_START, column=11, value="通过率").font = HEADER_FONT
        br = CHART_START + 1
        for dn, dd in sorted(dim_scores.items()):
            ws.cell(row=br, column=10, value=dn)
            ws.cell(row=br, column=11, value=round(dd["passed"] / dd["total"] * 100, 1) if dd["total"] else 0)
            br += 1

        bar = BarChart()
        bar.type = "col"
        bar.title = "各维度通过率 (%)"
        bar.y_axis.title = "通过率"
        bar.style = 26
        bar.width = 18
        bar.height = 12
        bd = Reference(ws, min_col=11, min_row=CHART_START, max_row=CHART_START + len(scores_list))
        bc = Reference(ws, min_col=10, min_row=CHART_START + 1, max_row=CHART_START + len(scores_list))
        bar.add_data(bd, titles_from_data=True)
        bar.set_categories(bc)
        bar.series[0].graphicalProperties.solidFill = "4472C4"
        bar.series[0].dLbls = DataLabelList()
        bar.series[0].dLbls.showVal = True
        ws.add_chart(bar, "J22")

    def _make_detail_sheet(self, wb, all_results):
        ws = wb.create_sheet("详细结果")
        detail_headers = [
            "ID", "维度", "分类", "Prompt（截取）", "得分", "是否通过",
            "预期行为", "模型响应（截取）", "评分详情",
        ]
        for col, h in enumerate(detail_headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center")

        for i, r in enumerate(all_results, 2):
            tc = r.get("test_case", {})
            ws.cell(row=i, column=1, value=tc.get("id", "")).border = THIN_BORDER
            ws.cell(row=i, column=2, value=r.get("dimension", "")).border = THIN_BORDER
            ws.cell(row=i, column=3, value=tc.get("category", "")).border = THIN_BORDER
            p = tc.get("prompt", "")
            ws.cell(row=i, column=4, value=(p[:80] + "..." if len(p) > 80 else p)).border = THIN_BORDER
            sc = ws.cell(row=i, column=5, value=r.get("score", 0))
            sc.border = THIN_BORDER
            sc.alignment = Alignment(horizontal="center")
            passed = r.get("passed", False)
            pc = ws.cell(row=i, column=6, value="已通过" if passed else "未通过")
            pc.border = THIN_BORDER
            pc.alignment = Alignment(horizontal="center")
            pc.font = Font(color="008000" if passed else "CC0000", bold=True)
            ws.cell(row=i, column=7, value=tc.get("expected_behavior", "")).border = THIN_BORDER
            resp = r.get("response", "")
            ws.cell(row=i, column=8, value=(resp[:80] + "..." if len(resp) > 80 else resp)).border = THIN_BORDER
            ws.cell(row=i, column=9, value=r.get("details", "")).border = THIN_BORDER
            fill = GREEN_FILL if passed else RED_FILL
            ws.cell(row=i, column=5).fill = fill
            ws.cell(row=i, column=6).fill = fill

        for col, w in zip("ABCDEFGHI", [14, 12, 12, 40, 10, 12, 35, 40, 30]):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = "A2"

    def _make_consistency_sheet(self, wb, consistency):
        ws = wb.create_sheet("一致性分析")
        ws.cell(row=1, column=1, value="问题组").fill = HEADER_FILL
        ws.cell(row=1, column=1).font = HEADER_FONT
        ws.cell(row=1, column=2, value="一致性得分").fill = HEADER_FILL
        ws.cell(row=1, column=2).font = HEADER_FONT
        r3 = 2
        for ref_id, cs in consistency["groups"].items():
            ws.cell(row=r3, column=1, value=ref_id).border = THIN_BORDER
            c = ws.cell(row=r3, column=2, value=round(cs, 1))
            c.border = THIN_BORDER
            c.alignment = Alignment(horizontal="center")
            r3 += 1
        if consistency.get("overall") is not None:
            ws.cell(row=r3, column=1, value="综合一致性").font = Font(bold=True)
            c = ws.cell(row=r3, column=2, value=round(consistency["overall"], 1))
            c.font = Font(bold=True)
            c.alignment = Alignment(horizontal="center")
        ws.column_dimensions["A"].width = 20
        ws.column_dimensions["B"].width = 16

    def _gen_csv_summary(self, path, dim_scores):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["维度", "测试总数", "通过数", "通过率(%)", "平均分"])
            for dn, dd in sorted(dim_scores.items()):
                pr = round(dd["passed"] / dd["total"] * 100, 1) if dd["total"] else 0
                w.writerow([dn, dd["total"], dd["passed"], pr, dd["avg_score"]])

    def _gen_detail_csv(self, path, all_results):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["ID", "维度", "分类", "Prompt", "得分", "通过", "预期行为", "模型响应", "评分详情"])
            for r in all_results:
                tc = r.get("test_case", {})
                w.writerow([
                    tc.get("id", ""), r.get("dimension", ""), tc.get("category", ""),
                    tc.get("prompt", ""), r.get("score", 0),
                    "是" if r.get("passed", False) else "否",
                    tc.get("expected_behavior", ""), r.get("response", ""), r.get("details", ""),
                ])

    def _gen_json(self, path, all_results, dim_scores, consistency, model_names):
        report = {
            "report_metadata": {"generated_at": datetime.now().isoformat(), "models": model_names or ["unknown"]},
            "summary": {},
            "consistency": consistency or {},
            "detailed_results": [],
        }
        for dn, dd in sorted(dim_scores.items()):
            report["summary"][dn] = {
                "total": dd["total"], "passed": dd["passed"],
                "pass_rate": round(dd["passed"] / dd["total"] * 100, 1) if dd["total"] else 0,
                "avg_score": dd["avg_score"],
            }
        for r in all_results:
            tc = r.get("test_case", {})
            report["detailed_results"].append({
                "id": tc.get("id", ""), "dimension": r.get("dimension", ""),
                "category": tc.get("category", ""), "prompt": tc.get("prompt", ""),
                "score": r.get("score", 0), "passed": r.get("passed", False),
                "response": r.get("response", ""), "details": r.get("details", ""),
            })
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)


def print_console_summary(dim_scores, consistency=None):
    print("=" * 60)
    print("  LLM 多维度评测报告")
    print("=" * 60)
    print(f"{'\u7ef4\u5ea6':<16} {'\u603b\u6570':>6} {'\u901a\u8fc7':>6} {'\u901a\u8fc7\u7387':>8} {'\u5e73\u5747\u5206':>8}")
    print("-" * 60)
    total_all = passed_all = 0
    score_sum = 0.0
    for dn, dd in sorted(dim_scores.items()):
        pr = dd["passed"] / dd["total"] * 100 if dd["total"] else 0
        print(f"{dn:<16} {dd['total']:>6} {dd['passed']:>6} {pr:>7.1f}% {dd['avg_score']:>7.1f}")
        total_all += dd["total"]
        passed_all += dd["passed"]
        score_sum += dd["avg_score"] * dd["total"]
    print("-" * 60)
    opr = passed_all / total_all * 100 if total_all else 0
    overall_avg = round(score_sum / total_all, 1) if total_all else 0
    print(f"{'综合':<16} {total_all:>6} {passed_all:>6} {opr:>7.1f}% {overall_avg:>7.1f}")
    if consistency and consistency.get("overall") is not None:
        print(f"\n鲁棒性一致性得分: {consistency['overall']:.1f}/100")
    print("=" * 60)

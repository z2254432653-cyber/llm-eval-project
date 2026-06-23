"""????????????????????????????"""

import importlib
import json
from pathlib import Path

from .scorer import score_response, compute_dimension_scores, compute_consistency_score
from .reporter import ReportGenerator, print_console_summary


class EvalRunner:
    """LLM ???????"""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.models: list = []
        self.all_results: list[dict] = []

    def load_models_from_config(self):
        """?????????????"""
        self.models = []
        models_cfg = self.config.get("models", {})
        for name, cfg in models_cfg.items():
            provider = cfg.get("provider", "openai")
            model_name = cfg.get("display_name", name)
            if provider == "openai":
                from models.openai_client import OpenAIClient
                client = OpenAIClient(model_name, cfg)
            elif provider == "ollama":
                from models.ollama_client import OllamaClient
                client = OllamaClient(model_name, cfg)
            elif provider == "mock":
                from models.mock_client import MockClient
                client = MockClient(model_name, cfg)
            else:
                raise ValueError(f"Unknown provider: {provider}")
            self.models.append(client)

    def load_test_cases(self) -> list[dict]:
        """?????? test_cases ?????????"""
        all_cases = []
        module_names = ["factuality", "reasoning", "robustness",
                        "edge_cases", "bias", "adversarial"]
        for mod_name in module_names:
            try:
                mod = importlib.import_module(f"test_cases.{mod_name}")
                if hasattr(mod, "TEST_CASES"):
                    all_cases.extend(mod.TEST_CASES)
            except ImportError as e:
                print(f"  [??] ???????? {mod_name}: {e}")
        return all_cases

    def run_evaluation(self, model_client) -> list[dict]:
        """??????????????"""
        test_cases = self.load_test_cases()
        print(f"  ??? {len(test_cases)} ?????")
        results = []
        for i, tc in enumerate(test_cases, 1):
            prompt = tc["prompt"]
            system = self.config.get("system_prompt", "")
            response = model_client.generate(prompt, system_prompt=system if system else None)
            scoring_result = score_response(tc, response)
            result = {
                "model_name": model_client.model_name,
                "dimension": tc["dimension"],
                "test_case": tc,
                "response": response,
                "score": scoring_result["score"],
                "passed": scoring_result["passed"],
                "details": scoring_result["details"],
            }
            results.append(result)
            icon = "V" if result["passed"] else "X"
            print(f"    [{i:>3}/{len(test_cases)}] {tc['id']:12s} {icon} {scoring_result['score']:3.0f}\u5206", end="")
            dim_short = tc["dimension"][:4]
            print(f"  [{dim_short}] {tc.get('category', ''):6s} {tc['prompt'][:40]:40s}")
        return results

    def run_all(self) -> dict:
        """?????????????????"""
        self.load_models_from_config()
        if not self.models:
            print("[??] ???????????? config.yaml")
            return {}
        all_model_results = {}
        for model in self.models:
            print(f"\n{'='*60}")
            print(f"  ????: {model.model_name}")
            print(f"{'='*60}")
            results = self.run_evaluation(model)
            all_model_results[model.model_name] = results
        return all_model_results

    def generate_report(self, all_model_results: dict) -> dict:
        """??????????"""
        reports = {}
        for model_name, results in all_model_results.items():
            print(f"\n{'='*60}")
            print(f"  ???? \u2014 {model_name}")
            print(f"{'='*60}")
            dim_scores = compute_dimension_scores(results)
            robustness_results = [r for r in results if r.get("dimension") == "\u9c81\u68d2\u6027"]
            consistency = compute_consistency_score(robustness_results) if robustness_results else None
            print_console_summary(dim_scores, consistency)
            gen = ReportGenerator(output_dir=f"reports/{model_name}")
            model_reports = gen.generate_all(results, dim_scores, consistency, model_names=[model_name])
            reports[model_name] = model_reports
        return reports

    def run_full(self) -> dict:
        """?????????????????"""
        all_results = self.run_all()
        if not all_results:
            return {}
        reports = self.generate_report(all_results)
        print(f"\n{'='*60}")
        print("  ???????????")
        print(f"{'='*60}")
        for model_name, report_files in reports.items():
            print(f"  [{model_name}]")
            for fmt, path in report_files.items():
                print(f"    {fmt.upper()}: {path}")
        print()
        return {"results": all_results, "reports": reports}

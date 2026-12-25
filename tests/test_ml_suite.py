"""Comprehensive tests for algotrace/ml_suite.py (Enforced Rule 10 compliance)."""

from __future__ import annotations

import json
import math
import random
import unittest
from contextlib import contextmanager
from pathlib import Path

from algotrace.algorithms import CATALOG, RUNNERS, register_module, run_algorithm
from algotrace.core import validate_dataset, validate_params
from algotrace.ml_suite import ML_SUITE_CATALOG, ML_SUITE_RUNNERS
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def registered_ml_suite():
    added = [k for k in ML_SUITE_CATALOG if k not in CATALOG]
    if added:
        register_module(
            {k: ML_SUITE_CATALOG[k] for k in added},
            {k: ML_SUITE_RUNNERS[k] for k in added},
        )
    try:
        yield
    finally:
        for k in added:
            CATALOG.pop(k, None)
            RUNNERS.pop(k, None)


def make_separable_2d(seed: int = 123, n_per_class: int = 12) -> list[list[float]]:
    rng = random.Random(seed)
    rows: list[list[float]] = []
    for _ in range(n_per_class):
        rows.append([round(rng.gauss(-2.5, 0.5), 4), round(rng.gauss(-2.0, 0.5), 4), 0])
    for _ in range(n_per_class):
        rows.append([round(rng.gauss(2.5, 0.5), 4), round(rng.gauss(2.0, 0.5), 4), 1])
    return rows


class MLSuiteContractTests(unittest.TestCase):
    def test_pure_stdlib_for_pyodide(self):
        assert_pure_stdlib(ROOT / "algotrace")

    def test_catalog_count_uniqueness_and_defaults(self):
        self.assertEqual(len(ML_SUITE_CATALOG), 42)
        self.assertEqual(set(ML_SUITE_CATALOG), set(ML_SUITE_RUNNERS))
        self.assertEqual(len({spec.title for spec in ML_SUITE_CATALOG.values()}), 42)
        for key, spec in ML_SUITE_CATALOG.items():
            assert_algorithm_contract(key, spec)
            self.assertEqual(spec.category, "ml")
            if spec.defaults:
                if "dataset" in spec.defaults:
                    validate_dataset(spec.defaults["dataset"])
                if "params" in spec.defaults:
                    validate_params(spec.defaults["params"])

    def test_all_ml_algorithms_smoke_contract(self):
        with registered_ml_suite():
            for key, spec in ML_SUITE_CATALOG.items():
                with self.subTest(algorithm=key):
                    assert_valid_run_result(key, spec, values=[4, 1, 3, 2, 5], target=3, trace_limit=60)


class MLSuiteConceptAndTreeTests(unittest.TestCase):
    def test_find_s_and_candidate_elimination_exact_enjoysport(self):
        with registered_ml_suite():
            fs = run_algorithm("find_s")["result"]
            self.assertEqual(fs["hypothesis"], ["Sunny", "Warm", "?", "Strong", "?", "?"])

            ce = run_algorithm("candidate_elimination")["result"]
            self.assertEqual(ce["S"], [["Sunny", "Warm", "?", "Strong", "?", "?"]])
            self.assertEqual(
                ce["G"],
                [
                    ["Sunny", "?", "?", "?", "?", "?"],
                    ["?", "Warm", "?", "?", "?", "?"],
                ],
            )
            self.assertTrue(ce["version_space_nonempty"])

    def test_decision_trees_playtennis_and_continuous(self):
        with registered_ml_suite():
            id3 = run_algorithm("id3_decision_tree")["result"]
            self.assertEqual(id3["root_attribute"], "f0")
            self.assertEqual(id3["accuracy"], 1.0)

            # With dict records, root_attribute uses exact column name "Outlook"
            from algotrace.ml_suite import PLAY_TENNIS_DATASET

            cols = ["Outlook", "Temperature", "Humidity", "Wind", "PlayTennis"]
            dict_tennis = [dict(zip(cols, row, strict=True)) for row in PLAY_TENNIS_DATASET]
            id3_named = run_algorithm("id3_decision_tree", dataset=dict_tennis)["result"]
            self.assertEqual(id3_named["root_attribute"], "Outlook")
            self.assertEqual(id3_named["accuracy"], 1.0)

            c45 = run_algorithm("c45_decision_tree", dataset=dict_tennis)["result"]
            self.assertEqual(c45["accuracy"], 1.0)

            sep = make_separable_2d()
            cart = run_algorithm("cart_tree", dataset=sep)["result"]
            self.assertGreaterEqual(cart["accuracy"], 0.90)


class MLSuiteConvergenceAndAccuracyTests(unittest.TestCase):
    def test_optimizers_backprop_and_logistic_convergence(self):
        with registered_ml_suite():
            gd = run_algorithm("gradient_descent")["result"]
            losses = gd["loss_history"]
            self.assertGreater(len(losses), 2)
            for i in range(1, len(losses)):
                self.assertLessEqual(losses[i], losses[i - 1] + 1e-9)
            self.assertLess(gd["final_loss"], 0.05)

            sgd = run_algorithm("sgd_optimizer")["result"]
            self.assertLess(sgd["final_loss"], sgd["initial_loss"] * 0.1)
            mbgd = run_algorithm("mini_batch_gd")["result"]
            self.assertLess(mbgd["final_loss"], mbgd["initial_loss"] * 0.1)

            xor = run_algorithm("ann_backpropagation")["result"]
            self.assertLess(xor["final_loss"], 0.02)
            self.assertLess(xor["final_loss"], xor["initial_loss"])
            self.assertEqual(xor["accuracy"], 1.0)
            self.assertEqual(xor["predictions"], [0, 1, 1, 0])

            sep = make_separable_2d()
            logreg = run_algorithm("logistic_regression", dataset=sep)["result"]
            l_hist = logreg["loss_history"]
            for i in range(1, len(l_hist)):
                self.assertLessEqual(l_hist[i], l_hist[i - 1] + 1e-9)
            self.assertLess(logreg["final_loss"], 0.2)
            self.assertGreaterEqual(logreg["accuracy"], 0.95)

            gb = run_algorithm("gradient_boosting_stumps")["result"]
            gb_hist = gb["loss_history"]
            for i in range(1, len(gb_hist)):
                self.assertLessEqual(gb_hist[i], gb_hist[i - 1] + 1e-9)
            self.assertLess(gb["final_loss"], gb_hist[0])

    def test_all_classifiers_meet_accuracy_threshold(self):
        with registered_ml_suite():
            sep = make_separable_2d(seed=99, n_per_class=12)
            for algo in (
                "perceptron_learning",
                "mlp_classifier",
                "cart_tree",
                "c45_decision_tree",
                "gaussian_naive_bayes",
                "knn_classifier",
                "weighted_knn",
                "logistic_regression",
                "linear_svm_hinge",
                "random_forest_bagging",
                "adaboost",
                "lda_fisher",
            ):
                with self.subTest(classifier=algo):
                    res = run_algorithm(algo, dataset=sep)["result"]
                    self.assertGreaterEqual(res["accuracy"], 0.85, f"{algo} got low accuracy {res['accuracy']}")

            gb_cls = run_algorithm("gradient_boosting_stumps", dataset=sep, params={"task": "classification"})["result"]
            self.assertGreaterEqual(gb_cls["accuracy"], 0.85)

            for nb in ("naive_bayes", "multinomial_naive_bayes", "bernoulli_naive_bayes"):
                res = run_algorithm(nb)["result"]
                self.assertGreaterEqual(res["accuracy"], 0.85, f"{nb} got low accuracy {res['accuracy']}")

    def test_bayesian_network_exact_enumeration(self):
        with registered_ml_suite():
            alarm = run_algorithm("bayesian_network_inference")["result"]
            self.assertAlmostEqual(alarm["posterior"]["True"], 0.284172, places=5)
            self.assertAlmostEqual(alarm["posterior"]["False"], 0.715828, places=5)

            rain = run_algorithm("bayesian_network_inference", params={"preset": "rain_sprinkler"})["result"]
            self.assertAlmostEqual(rain["posterior"]["True"], 0.357688, places=5)

    def test_clustering_and_em_monotonic_log_likelihood(self):
        with registered_ml_suite():
            em = run_algorithm("em_gmm_clustering")["result"]
            ll = em["log_likelihood_history"]
            self.assertGreater(len(ll), 2)
            for i in range(1, len(ll)):
                self.assertGreaterEqual(ll[i], ll[i - 1] - 1e-6)
            self.assertEqual(len(set(em["labels"])), 3)

            km = run_algorithm("kmeans_clustering")["result"]
            inertia = km["inertia_history"]
            for i in range(1, len(inertia)):
                self.assertLessEqual(inertia[i], inertia[i - 1] + 1e-6)
            self.assertEqual(len(set(km["labels"])), 3)

            for algo in ("kmedoids_clustering", "agglomerative_clustering", "divisive_clustering", "mean_shift_clustering"):
                res = run_algorithm(algo)["result"]
                self.assertEqual(len(set(res["labels"])), 3)

            db = run_algorithm("dbscan_clustering")["result"]
            self.assertEqual(db["n_clusters"], 3)
            self.assertEqual(db["noise_count"], 0)

    def test_regression_dim_reduction_association_and_rl(self):
        with registered_ml_suite():
            slr = run_algorithm("simple_linear_regression")["result"]
            self.assertGreater(slr["r2"], 0.99)
            self.assertAlmostEqual(slr["slope"], 2.0, delta=0.15)

            mlr = run_algorithm("multiple_linear_regression")["result"]
            self.assertGreater(mlr["r2"], 0.99)

            poly = run_algorithm("polynomial_regression")["result"]
            self.assertGreater(poly["r2"], 0.99)

            ridge = run_algorithm("ridge_regression")["result"]
            self.assertGreater(ridge["r2"], 0.95)

            lasso = run_algorithm("lasso_regression")["result"]
            self.assertGreater(lasso["r2"], 0.95)

            lwr = run_algorithm("locally_weighted_regression")["result"]
            self.assertLess(lwr["mse"], 0.05)

            pca = run_algorithm("pca_power_iteration")["result"]
            self.assertGreater(pca["explained_variance_ratio"][0], 0.95)

            apr = run_algorithm("apriori_association")["result"]
            fpg = run_algorithm("fp_growth")["result"]
            apr_sets = {(tuple(x["items"]), round(x["support"], 4)) for x in apr["frequent_itemsets"]}
            fpg_sets = {(tuple(x["items"]), round(x["support"], 4)) for x in fpg["frequent_itemsets"]}
            self.assertEqual(apr_sets, fpg_sets)
            self.assertGreater(len(apr_sets), 0)

            ql = run_algorithm("q_learning")["result"]
            sarsa = run_algorithm("sarsa_rl")["result"]
            self.assertTrue(ql["reached_goal"])
            self.assertTrue(sarsa["reached_goal"])
            self.assertGreater(ql["final_avg_reward"], 0.0)


class MLSuiteStabilityAndReproducibilityTests(unittest.TestCase):
    def test_zero_variance_collinear_single_row_and_empty_stability(self):
        with registered_ml_suite():
            zero_var_cls = [[5.0, 5.0, 0], [5.0, 5.0, 1], [5.0, 5.0, 0], [5.0, 5.0, 1]]
            collinear_reg = [[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [3.0, 6.0, 9.0], [4.0, 8.0, 12.0]]
            single_row = [[1.0, 2.0, 1]]
            single_class = [[1.0, 2.0, 1], [2.0, 3.0, 1], [3.0, 4.0, 1]]

            for key, spec in ML_SUITE_CATALOG.items():
                if spec.input_mode != "dataset":
                    continue
                for case_name, ds in (
                    ("empty", []),
                    ("single_row", single_row),
                    ("zero_var", zero_var_cls),
                    ("collinear", collinear_reg),
                    ("single_class", single_class),
                ):
                    with self.subTest(algorithm=key, case=case_name):
                        run = run_algorithm(key, dataset=ds, trace_limit=20)
                        serialized = json.dumps(run, allow_nan=False)
                        self.assertNotIn("NaN", serialized)
                        self.assertNotIn("Infinity", serialized)
                        # Check result finite numbers explicitly
                        for val in run["result"].values() if isinstance(run["result"], dict) else []:
                            if isinstance(val, float):
                                self.assertTrue(math.isfinite(val))

    def test_seeded_reproducibility(self):
        with registered_ml_suite():
            seeded_algos = (
                "ann_backpropagation",
                "sgd_optimizer",
                "mini_batch_gd",
                "mlp_classifier",
                "kmeans_clustering",
                "kmedoids_clustering",
                "em_gmm_clustering",
                "random_forest_bagging",
                "q_learning",
                "sarsa_rl",
            )
            for key in seeded_algos:
                with self.subTest(algorithm=key):
                    r1 = run_algorithm(key, params={"seed": 314})
                    r2 = run_algorithm(key, params={"seed": 314})
                    self.assertEqual(r1["result"], r2["result"])
                    self.assertEqual(r1["events"], r2["events"])


if __name__ == "__main__":
    unittest.main()

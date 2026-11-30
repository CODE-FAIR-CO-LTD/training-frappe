"""Gate for exercise tests.

Exercise tests are skipped unless you switch them on for a site:

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
    bench --site ft-test.localhost set-config enable_exercise_tests 0

(or, for one run only: ``FT_EXERCISES=1 bench --site ... run-tests --module ...``)

Why skipped by default? The baseline suite (``bench run-tests --app factory_training``)
must always pass on the reference application. Exercise tests fail *on purpose* until the
trainee implements the exercise.

Write exercise tests so that the module can be imported even when the feature does not
exist yet: import new modules / DocTypes *inside* the test methods, not at the top of the file.
"""

import os
import unittest

import frappe

from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


def exercise_tests_enabled() -> bool:
	return bool(frappe.conf.get("enable_exercise_tests") or os.environ.get("FT_EXERCISES"))


def exercise(exercise_id: str):
	"""Class decorator: ``@exercise("EX02")`` skips the class unless exercise tests are enabled."""
	return unittest.skipUnless(
		exercise_tests_enabled(),
		f"{exercise_id}: exercise test (enable with `bench --site <site> set-config enable_exercise_tests 1`)",
	)


class ExerciseTestCase(MaintenanceTestCase):
	"""Base class for exercise tests: all helpers of MaintenanceTestCase are available."""

import unittest
from types import SimpleNamespace

from fastapi import HTTPException

from rbac import OFFICIAL_ROLES, ROLE_PERMISSIONS, canonical_role, has_permission, require_permission


class RolePolicyTests(unittest.TestCase):
    def test_five_official_roles_have_distinct_least_privilege_policies(self):
        self.assertEqual(len(OFFICIAL_ROLES), 5)
        self.assertEqual(set(ROLE_PERMISSIONS) & set(OFFICIAL_ROLES), set(OFFICIAL_ROLES))
        civil = SimpleNamespace(role="Civil Engineer")
        inspector = SimpleNamespace(role="Infrastructure Inspector")
        maintenance = SimpleNamespace(role="Maintenance Engineer")
        manager = SimpleNamespace(role="Infrastructure Manager")
        admin = SimpleNamespace(role="Administrator")
        self.assertTrue(has_permission(civil, "engineering_review.update"))
        self.assertFalse(has_permission(civil, "analytics.view"))
        self.assertFalse(has_permission(civil, "images.upload"))
        self.assertFalse(has_permission(civil, "analysis.run"))
        self.assertFalse(has_permission(civil, "assignments.view_assigned"))
        self.assertFalse(has_permission(civil, "roles.manage"))
        self.assertTrue(has_permission(inspector, "images.upload"))
        self.assertTrue(has_permission(inspector, "assets.create"))
        self.assertTrue(has_permission(inspector, "assignments.view_assigned"))
        self.assertTrue(has_permission(inspector, "analysis.run"))
        self.assertFalse(has_permission(inspector, "mapping.view"))
        self.assertFalse(has_permission(inspector, "maintenance.create"))
        self.assertFalse(has_permission(inspector, "assets.delete"))
        self.assertTrue(has_permission(maintenance, "maintenance.update"))
        self.assertTrue(has_permission(maintenance, "maintenance.create"))
        self.assertTrue(has_permission(maintenance, "maintenance.assign"))
        self.assertTrue(has_permission(manager, "maintenance.assign"))
        self.assertFalse(has_permission(maintenance, "models.view"))
        self.assertTrue(has_permission(manager, "dashboard.view"))
        self.assertTrue(has_permission(manager, "analytics.view"))
        self.assertTrue(has_permission(manager, "mapping.view"))
        self.assertTrue(has_permission(manager, "engineering_review.view"))
        self.assertFalse(has_permission(manager, "models.view"))
        self.assertFalse(has_permission(manager, "assets.create"))
        self.assertFalse(has_permission(manager, "assets.update"))
        self.assertTrue(has_permission(admin, "roles.manage"))
        self.assertTrue(has_permission(admin, "audit_logs.view"))
        self.assertFalse(has_permission(admin, "images.upload"))
        for non_reviewer in (inspector, maintenance, manager):
            self.assertFalse(has_permission(non_reviewer, "engineering_review.update"))
        viewer_permissions = ROLE_PERMISSIONS["Legacy Viewer"]
        self.assertEqual(viewer_permissions, frozenset({"assets.view"}))
        self.assertFalse(has_permission(SimpleNamespace(role="viewer"), "dashboard.view"))
        self.assertFalse(has_permission(SimpleNamespace(role="viewer"), "analysis.view"))
        self.assertFalse(has_permission(SimpleNamespace(role="viewer"), "maintenance.view"))
        self.assertFalse(has_permission(SimpleNamespace(role="reviewer"), "engineering_review.update"))
        self.assertEqual(canonical_role("viewer"), "Legacy Viewer")
        self.assertEqual(canonical_role("inspector"), "Infrastructure Inspector")

    def test_permission_dependency_returns_403_for_missing_access(self):
        check = require_permission("assets.delete")
        with self.assertRaises(HTTPException) as raised:
            check(SimpleNamespace(role="Infrastructure Inspector"))
        self.assertEqual(raised.exception.status_code, 403)

    def test_permission_dependency_allows_authorized_role(self):
        check = require_permission("maintenance.update")
        user = SimpleNamespace(role="Maintenance Engineer")
        self.assertIs(check(user), user)


if __name__ == "__main__":
    unittest.main()

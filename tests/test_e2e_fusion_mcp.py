import types
import unittest
from unittest.mock import MagicMock

from tests.adsk_mock import (
    FakeCollection,
    FakePoint3D,
    install_adsk_mocks,
    make_fake_body,
    make_fake_component,
)

install_adsk_mocks()

import adsk.core  # noqa: E402
from tests import e2e_fusion_mcp  # noqa: E402


class TestE2EFusionMcp(unittest.TestCase):
    def test_e2e_runner_executes_all_checks_and_closes_temp_doc(self):
        root = make_fake_component("Root")

        # Give generated bodies realistic faces, edges, area, length, and shrinking volume
        vol_counter = [1000.0]
        ext_count = [0]

        def _make_rich_body(name="B", dx=3.81, dy=8.89, dz=243.84):
            b = make_fake_body(name, dx, dy, dz, visible=True, parent=root)
            edge = types.SimpleNamespace(
                length=20.0,
                startVertex=types.SimpleNamespace(geometry=FakePoint3D(0.0, 0.0, 0.0)),
                endVertex=types.SimpleNamespace(geometry=FakePoint3D(0.0, 20.0, 0.0)),
            )
            face = types.SimpleNamespace(
                area=100.0,
                edges=FakeCollection([edge]),
                vertices=FakeCollection([
                    types.SimpleNamespace(geometry=FakePoint3D(0.0, 0.0, 0.0)),
                    types.SimpleNamespace(geometry=FakePoint3D(10.0, 0.0, 0.0)),
                    types.SimpleNamespace(geometry=FakePoint3D(10.0, 20.0, 0.0)),
                    types.SimpleNamespace(geometry=FakePoint3D(0.0, 20.0, 0.0)),
                ]),
                body=b,
            )
            b.faces = FakeCollection([face])

            class _VolBody(types.SimpleNamespace):
                @property
                def volume(self_inner):
                    vol_counter[0] -= 1.0
                    return vol_counter[0]

            vb = _VolBody(**b.__dict__)
            face.body = vb
            return vb

        orig_add_ext = root.features.extrudeFeatures.add

        def _rich_extrude(inp):
            res = orig_add_ext(inp)
            if getattr(inp, "_op", 0) == 0:
                ext_count[0] += 1
                if ext_count[0] == 2:
                    vb = _make_rich_body("Sheet", 1.825625, 60.96, 121.92)
                else:
                    vb = _make_rich_body("Stud")
                root.bRepBodies[-1] = vb
                res.bodies = FakeCollection([vb])
            return res

        root.features.extrudeFeatures.add = _rich_extrude
        design = types.SimpleNamespace(rootComponent=root, activeComponent=root)

        mock_doc = MagicMock()
        app = MagicMock()
        app.activeProduct = design
        app.documents.add.return_value = mock_doc
        adsk.core.Application.get.return_value = app
        adsk.core.DocumentTypes = types.SimpleNamespace(FusionDesignDocumentType=0)

        payload = e2e_fusion_mcp.run(None)
        self.assertTrue(payload["passed"], msg=payload.get("error"))
        self.assertEqual(len(payload["tests"]), 6)
        mock_doc.close.assert_called_once_with(False)

    def test_e2e_runner_reports_errors_and_still_closes_doc(self):
        mock_doc = MagicMock()
        app = MagicMock()
        app.activeProduct = None
        app.documents.add.return_value = mock_doc
        adsk.core.Application.get.return_value = app
        adsk.core.DocumentTypes = types.SimpleNamespace(FusionDesignDocumentType=0)

        payload = e2e_fusion_mcp.run(None)
        self.assertFalse(payload["passed"])
        self.assertIn("error", payload)
        mock_doc.close.assert_called_once_with(False)


if __name__ == "__main__":
    unittest.main()

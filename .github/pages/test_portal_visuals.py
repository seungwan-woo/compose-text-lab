"""Check the boundary between reviewed assets and the public Pages origin."""

import unittest

from portal import validate_visual


class VisualPolicyTest(unittest.TestCase):
    def test_local_marker_and_editable_drawio_are_allowed(self):
        validate_visual("issue-15.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><path marker-end="url(#end)"/></svg>')
        validate_visual("issue-15.drawio", b'<mxfile><diagram><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>')

    def test_active_svg_is_rejected(self):
        elements = (
            '<script/>',
            '<path onclick="alert(1)"/>',
            '<a href="https://example.org/"><path/></a>',
            '<path style="fill:url(https://example.org/example.svg)"/>',
            '<foreignObject/>',
            '<use xml:base="https://example.org/" href="#remote"/>',
        )
        for element in elements:
            with self.subTest(element=element), self.assertRaises(ValueError):
                validate_visual("issue-15.svg", f'<svg xmlns="http://www.w3.org/2000/svg">{element}</svg>'.encode())

    def test_extension_does_not_make_html_an_image(self):
        with self.assertRaises(ValueError):
            validate_visual("issue-15.png", b"<html></html>")

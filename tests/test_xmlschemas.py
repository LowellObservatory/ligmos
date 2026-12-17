"""Tests for ligmos.utils.xmlschemas schema/sample lookup.

These exercise the importlib.resources-based resource lookups
(the pkg_resources replacement) against the *installed* package, so
they also verify that the schemas and xmlsamples ship in the wheel.
"""
import xmlschema

from ligmos.utils import xmlschemas


def test_check_schema_found():
    schema = xmlschemas.checkSchema("lig.joe.spy")
    assert isinstance(schema, xmlschema.XMLSchema)


def test_check_schema_missing_returns_none(capsys):
    assert xmlschemas.checkSchema("no.such.topic") is None


def test_check_sample_found():
    sample = xmlschemas.checkSample("lig.joe.spy")
    assert isinstance(sample, str)
    assert len(sample) > 0
    assert sample.lstrip().startswith("<")


def test_check_sample_missing_returns_empty(capsys):
    assert xmlschemas.checkSample("no.such.topic") == ""


def test_schema_dicter_contains_known_topic(capsys):
    sdict = xmlschemas.schemaDicter()
    assert "lig.joe.spy" in sdict
    assert isinstance(sdict["lig.joe.spy"], xmlschema.XMLSchema)


def test_schema_dicter_external_path(capsys, tmp_path):
    # External basepath must work exactly like the packaged one
    from importlib.resources import files
    src = files("ligmos").joinpath("schemas")
    # Copy the schema tree into tmp and point schemaDicter at it
    import shutil
    shutil.copytree(str(src), str(tmp_path / "schemas"))
    sdict = xmlschemas.schemaDicter(schemaBasePath=str(tmp_path / "schemas"))
    assert "lig.joe.spy" in sdict


_MIN_XSD = (
    '<?xml version="1.0"?>\n'
    '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">\n'
    '  <xs:element name="foo" type="xs:string"/>\n'
    '</xs:schema>\n'
)


def test_schema_dicter_mixed_plain_and_versioned(capsys, tmp_path):
    # Regression: a topic with both a plain schema and versioned
    # ones crashed (AttributeError on XMLSchema.update) or silently
    # dropped an entry, depending on load order.
    (tmp_path / "foo.xsd").write_text(_MIN_XSD, encoding="utf-8")
    (tmp_path / "foo.@1_0.xsd").write_text(_MIN_XSD, encoding="utf-8")
    sdict = xmlschemas.schemaDicter(schemaBasePath=str(tmp_path))
    assert isinstance(sdict["foo"], dict)
    assert "1.0" in sdict["foo"]
    assert "latest" in sdict["foo"]


def test_schema_dicter_versioned_key_order_deterministic(capsys, tmp_path):
    # Regression: versioned-dict key order followed the filesystem
    # listing; sorted version tags with the reserved 'latest' key
    # last keeps parserFlatPacket's try-in-order resolution stable.
    (tmp_path / "bar.@2_0_0.xsd").write_text(_MIN_XSD, encoding="utf-8")
    (tmp_path / "bar.@1_0_0.xsd").write_text(_MIN_XSD, encoding="utf-8")
    (tmp_path / "bar.xsd").write_text(_MIN_XSD, encoding="utf-8")
    sdict = xmlschemas.schemaDicter(schemaBasePath=str(tmp_path))
    assert list(sdict["bar"].keys()) == ["1.0.0", "2.0.0", "latest"]

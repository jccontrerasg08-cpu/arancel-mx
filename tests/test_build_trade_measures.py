from datetime import date

from scripts.build_trade_measures import build, classify


def test_classify_reads_procedure_stage_and_origin_from_the_title_only():
    assert classify(
        "Resolución preliminar del procedimiento administrativo de investigación antidumping sobre las importaciones "
        "de cables de acero originarias de la Federación de Malasia y la República Socialista de Vietnam, "
        "independientemente del país de procedencia."
    ) == {"kind": "trade_remedy", "procedure": "investigación antidumping", "stage": "preliminar",
          "origin": "Federación de Malasia y la República Socialista de Vietnam"}
    assert classify("Resolución por la que se declara el inicio del procedimiento administrativo de examen de vigencia "
                    "de la cuota compensatoria impuesta a las importaciones de ferrosilicomanganeso originarias de la "
                    "República de la India, independientemente del país de procedencia.")["procedure"] == "examen de vigencia"
    assert classify("Aviso sobre la vigencia de cuotas compensatorias.") == {
        "kind": "trade_remedy", "procedure": "aviso", "stage": "", "origin": ""}
    assert classify("Resolución que modifica el Anexo 2 de la diversa que establece el mecanismo para garantizar el pago de "
                    "contribuciones en mercancías sujetas a precios estimados por la Secretaría de Hacienda y Crédito "
                    "Público.")["kind"] == "estimated_price"
    assert classify("Acuerdo por el que se da a conocer el cupo para importar ganado bovino en pie bajo el arancel-cupo "
                    "que se indica.")["kind"] == "quota"
    assert classify("Acuerdo Técnico por el que se incorpora el aguacate como producto sujeto al certificado laboral para "
                    "la agroexportación.") == {"kind": "permit", "procedure": "regulación de STPS", "stage": "", "origin": ""}
    assert classify("Acuerdo que establece la clasificación y codificación de mercancías cuya importación y exportación "
                    "está sujeta a regulación por parte de la Secretaría de Agricultura y Desarrollo Rural."
                    )["procedure"] == "regulación de SADER"
    assert classify("Acuerdo que establece las mercancías cuya importación está sujeta a regulación por parte de la "
                    "Secretaría de Salud.")["procedure"] == "regulación de Salud"
    assert classify("Resolución que modifica la diversa por la que se expiden los formatos oficiales de los avisos e "
                    "informes que deben presentar quienes realicen actividades vulnerables.") is None


def test_build_links_each_remedy_to_its_fractions_and_skips_the_rest():
    days = {
        date(2026, 11, 30): [
            {"code": "5805846", "publication_date": "2026-11-30", "url": "https://dof.gob.mx/nota_detalle.php?codigo=5805846",
             "text_sha256": "a" * 64, "tariff_items": ["6911.10.01", "6912.00.01", "6912.00.01", "69.11"],
             "title": "Resolución final de la investigación antidumping sobre las importaciones de vajillas originarias de "
                      "la República Popular China, independientemente del país de procedencia."},
            {"code": "2", "title": "Resolución antidumping sin fracciones citadas", "tariff_items": []},
            {"code": "3", "title": "Resolución sobre actividades vulnerables", "tariff_items": ["3917.40.01"]},
        ],
    }
    result = build(date(2026, 11, 28), date(2026, 11, 30), load_day=days.get)
    assert result["certified"] is False
    # The period starts on the first day with a capture, not on the first day asked for.
    assert result["period"] == {"start": "2026-11-30", "end": "2026-11-30", "daysWithCapture": 1}
    [measure] = result["measures"]
    assert measure["note"] == "5805846" and measure["fractions"] == ["69111001", "69120001"]
    assert result["byFraction"] == {"69111001": [0], "69120001": [0]}
    assert not any(key in measure for key in ("duty", "rate", "amount"))


def test_se_rules_amendments_are_typed_by_the_annex_their_text_names():
    title = ("Acuerdo que modifica el diverso por el que la Secretaría de Economía emite reglas y criterios de carácter "
             "general en materia de comercio exterior.")
    assert classify(title, "…se modifica el Anexo 2.4.1 del Acuerdo…")["kind"] == "nom"
    assert classify(title, "…los Anexos… se reforma el Anexo 2.2.1 y el Anexo 2.2.2…") == {
        "kind": "permit", "procedure": "modificación del Anexo 2.2.1 y 2.2.2", "stage": "", "origin": ""}
    assert classify(title, "sin anexo citado") is None


def test_treaty_tigie_and_nico_notes_are_typed_and_treaties_name_the_partner():
    assert classify("Acuerdo por el que se da a conocer la Decisión No. 11 de la Comisión de Libre Comercio del Tratado de "
                    "Libre Comercio entre la República de Chile y los Estados Unidos Mexicanos.") == {
        "kind": "treaty", "procedure": "decisión de comisión de tratado", "stage": "", "origin": "República de Chile"}
    assert classify("Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación y de "
                    "Exportación.")["kind"] == "tigie_amendment"
    assert classify("Acuerdo que modifica al diverso por el que se dan a conocer los Números de Identificación Comercial "
                    "(NICO) y sus tablas de correlación.")["kind"] == "nico"
    # A quota under a treaty stays a quota: the treaty pattern only applies when nothing else matched.
    assert classify("Acuerdo por el que se da a conocer el cupo para importar carne originaria de la República de "
                    "Colombia, conforme al Tratado de Libre Comercio entre los Estados Unidos Mexicanos y la República "
                    "de Colombia.")["kind"] == "quota"


def test_rgce_amendments_count_only_when_the_title_lists_annex_10_and_prosec_decrees_are_typed():
    assert classify("Primera Resolución de Modificaciones a las Reglas Generales de Comercio Exterior para 2027 y "
                    "anexos 1, 10 y 22.") == {
        "kind": "rgce_amendment", "procedure": "modificación de los Anexos 1, 10 y 22",
        "stage": "", "origin": "",
    }
    assert classify("Quinta Resolución de Modificaciones a las Reglas Generales de Comercio Exterior para 2027 y "
                    "Anexo 10.")["kind"] == "sector_register"
    assert classify(
        "Anexos 2, 6, 7, 8, 9, 10, 12, 14, 16, 17, 21, 22, 23, 27, 28, 29 y 30 de la Tercera "
        "Resolución de Modificaciones a las Reglas Generales de Comercio Exterior para 2020."
    )["kind"] == "rgce_amendment"
    assert classify(
        "Anexos 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19 y 20 de las Reglas "
        "Generales de Comercio Exterior para 2026."
    )["kind"] == "rgce_amendment"
    # The real 2026 amendments, none of which changes Annex 10.
    for annexes in ("anexos 1, 2 y 22", "anexos 1, 18, 21, 22 y 29", "Anexo 2"):
        assert classify("Resolución de Modificaciones a las Reglas Generales de Comercio Exterior para 2026 y "
                        f"{annexes}.") is None
    assert classify("Decreto por el que se modifica el diverso por el que se establecen diversos Programas de "
                    "Promoción Sectorial.") == {"kind": "prosec", "procedure": "decreto PROSEC", "stage": "", "origin": ""}


def test_origin_parser_handles_del_and_does_not_merge_separate_investigations():
    thailand = classify(
        "Resolución final del procedimiento administrativo de investigación antidumping sobre las importaciones "
        "de piña en almíbar originarias del Reino de Tailandia, la República de Filipinas y la República de Indonesia, "
        "independientemente del país de procedencia."
    )
    assert thailand["origin"] == "Reino de Tailandia, la República de Filipinas y la República de Indonesia"
    spain = classify(
        "Resolución Final del procedimiento administrativo de revisión de las cuotas compensatorias impuestas "
        "a las importaciones de vigas de acero tipo I y tipo H originarias del Reino de España, "
        "independientemente del país de procedencia."
    )
    assert spain["origin"] == "Reino de España"

    mixed = classify(
        "Resolución por la que se acepta la solicitud de parte interesada y se declara el inicio del procedimiento "
        "administrativo de investigación antidumping sobre las importaciones de aceros laminados en frío originarias "
        "de los Estados Unidos de América, Federación de Malasia y la República Popular China, y de la investigación "
        "antisubvención sobre las importaciones de aceros laminados en frío originarias de los Estados Unidos de América, "
        "independientemente del país de procedencia."
    )
    assert mixed["procedure"] == "investigaciones antidumping y antisubvenciones"
    assert mixed["origin"] == ""
    assert "ámbitos de origen distintos" in mixed["scopeNote"]


def test_tigie_and_prosec_and_multi_decree_instruments_are_not_reduced_to_one_keyword():
    pair = classify(
        "Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación y de "
        "Exportación, y el Decreto por el que se establecen diversos Programas de Promoción Sectorial."
    )
    assert pair["kind"] == "multi_instrument_amendment"
    assert pair["procedure"] == "modificación de TIGIE y PROSEC"
    assert pair["relatedKinds"] == ["tigie_amendment", "prosec"]
    assert "más de un instrumento" in pair["scopeNote"]

    broad = classify(
        "Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación y de "
        "Exportación, el Decreto para el apoyo de la competitividad de la industria automotriz terminal y el "
        "impulso al desarrollo del mercado interno de automóviles, el Decreto para el Fomento de la Industria "
        "Manufacturera, Maquiladora y de Servicios de Exportación, el Decreto por el que se establece el impuesto "
        "general de importación para la región fronteriza y la franja fronteriza norte, el Decreto de la zona libre "
        "de Chetumal, el Decreto por el que se establecen diversos Programas de Promoción Sectorial, el Decreto por "
        "el que se regula la importación definitiva de vehículos usados y los diversos por los que se establecen aranceles-cupo."
    )
    assert broad["kind"] == "multi_instrument_amendment"
    assert broad["relatedKinds"] == ["tigie_amendment", "prosec", "quota"]
    assert "varios instrumentos" in broad["scopeNote"]


def test_mixed_antidumping_antisubsidy_initiation_is_not_a_duty_imposition():
    title = (
        "Resolución por la que se acepta la solicitud de parte interesada y se declara el inicio del procedimiento "
        "administrativo de investigación antidumping sobre las importaciones de aceros laminados en frío originarias "
        "de los Estados Unidos de América, Federación de Malasia y la República Popular China, y de la investigación "
        "antisubvención sobre las importaciones de aceros laminados en frío originarias de los Estados Unidos de América, "
        "independientemente del país de procedencia."
    )
    result = classify(title)
    assert result["kind"] == "trade_remedy"
    assert result["procedure"] == "investigaciones antidumping y antisubvenciones"
    assert result["stage"] == "inicio"
    assert result["origin"] == ""
    assert "ámbitos de origen distintos" in result["scopeNote"]

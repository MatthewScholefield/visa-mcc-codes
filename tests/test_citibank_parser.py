from __future__ import annotations

import textwrap

from mcc_parser.citibank_parser import (
    _find_segments,
    _is_noise,
    _parse_abbreviation,
    _parse_brands,
    parse_line,
    parse_text,
)
from mcc_parser.models import MCCData


class TestParseBrands:
    def test_v_and_m(self) -> None:
        assert _parse_brands("V, M") == ["V", "M"]

    def test_v_only(self) -> None:
        assert _parse_brands("V") == ["V"]

    def test_m_only(self) -> None:
        assert _parse_brands("M") == ["M"]

    def test_tsys(self) -> None:
        assert _parse_brands("TSYS") == ["TSYS"]


class TestParseAbbreviation:
    def test_visa_suffix(self) -> None:
        abbrev = _parse_abbreviation("UNITED AIR (V)")
        assert abbrev.abbreviation == "UNITED AIR"
        assert abbrev.payment_brand == "V"

    def test_mastercard_suffix(self) -> None:
        abbrev = _parse_abbreviation("UNITED (M)")
        assert abbrev.abbreviation == "UNITED"
        assert abbrev.payment_brand == "M"

    def test_no_suffix(self) -> None:
        abbrev = _parse_abbreviation("AEROFLOT")
        assert abbrev.abbreviation == "AEROFLOT"
        assert abbrev.payment_brand is None

    def test_hyphenated(self) -> None:
        abbrev = _parse_abbreviation("AIR-INDIA (V)")
        assert abbrev.abbreviation == "AIR-INDIA"
        assert abbrev.payment_brand == "V"


class TestParseLine:
    def test_mcc_with_desc_and_brands(self) -> None:
        line = "       0742          Veterinary Services                                   V, M"
        parsed = parse_line(line)
        assert parsed.mcc == "0742"
        assert parsed.description == "Veterinary Services"
        assert parsed.brands == "V, M"
        assert parsed.abbreviation is None

    def test_mcc_only(self) -> None:
        line = "        4111"
        parsed = parse_line(line)
        assert parsed.mcc == "4111"
        assert parsed.description is None
        assert parsed.brands is None

    def test_mcc_with_desc_brands_abbrev(self) -> None:
        line = "      3004          Dragon Airlines                           V, M                   DRAGONAIR"
        parsed = parse_line(line)
        assert parsed.mcc == "3004"
        assert parsed.description == "Dragon Airlines"
        assert parsed.brands == "V, M"
        assert parsed.abbreviation == "DRAGONAIR"

    def test_standalone_abbreviation(self) -> None:
        line = "                                                                                     UNITED AIR (V)"
        parsed = parse_line(line)
        assert parsed.mcc is None
        assert parsed.description is None
        assert parsed.brands is None
        assert parsed.abbreviation == "UNITED AIR (V)"

    def test_desc_and_brands_no_mcc(self) -> None:
        line = "                     Transportation–Suburban and Local Commuter             V, M"
        parsed = parse_line(line)
        assert parsed.mcc is None
        assert parsed.description is not None
        assert "Transportation" in parsed.description
        assert parsed.brands == "V, M"

    def test_desc_only(self) -> None:
        line = "                     Passenger, including Ferries"
        parsed = parse_line(line)
        assert parsed.mcc is None
        assert parsed.description is not None
        assert "Passenger" in parsed.description
        assert parsed.brands is None

    def test_desc_and_abbrev(self) -> None:
        line = "                    Linea Aeropostal Venezolana                                      LAV AIR (V)"
        parsed = parse_line(line)
        assert parsed.mcc is None
        assert parsed.description is not None
        assert "Linea Aeropostal" in parsed.description
        assert parsed.abbreviation == "LAV AIR (V)"

    def test_empty_line(self) -> None:
        parsed = parse_line("")
        assert parsed.mcc is None
        assert parsed.description is None
        assert parsed.brands is None
        assert parsed.abbreviation is None

    def test_mcc_with_brands_no_desc(self) -> None:
        line = "       3185                                                   V, M"
        parsed = parse_line(line)
        assert parsed.mcc == "3185"
        assert parsed.description is None
        assert parsed.brands == "V, M"

    def test_brands_with_trailing_whitespace(self) -> None:
        line = "       0742          Veterinary Services                                   V, M   "
        parsed = parse_line(line)
        assert parsed.brands == "V, M"


class TestIsNoise:
    def test_empty(self) -> None:
        assert _is_noise("") is False

    def test_section_header(self) -> None:
        assert _is_noise("MCCs 0001–1499 (Agricultural Services)") is True

    def test_table_header(self) -> None:
        assert _is_noise("       MCC           Description                                            Valid Payment Brand(s)") is True

    def test_valid_entry(self) -> None:
        assert _is_noise("       0742          Veterinary Services                                   V, M") is False

    def test_figure_ref(self) -> None:
        assert _is_noise("Figure 2-1. Agricultural Services MCCs") is True

    def test_citi_footer(self) -> None:
        assert _is_noise("citi.com/treasuryandtradesolutions") is True


class TestFindSegmentsCitibank:
    def test_multiple_columns(self) -> None:
        line = "       0742          Veterinary Services                                   V, M"
        segs = _find_segments(line)
        assert len(segs) == 3
        assert segs[0] == (7, "0742")
        assert segs[1][1] == "Veterinary Services"
        assert segs[2][1] == "V, M"

    def test_far_right_segment(self) -> None:
        line = "                                                                                     UNITED AIR (V)"
        segs = _find_segments(line)
        assert len(segs) == 1
        assert segs[0][1] == "UNITED AIR (V)"


class TestParseTextSimple:
    def test_simple_general_entry(self) -> None:
        raw = textwrap.dedent("""\
            General Merchant Category Codes
            MCCs 0001–1499 (Agricultural Services)
            The following table includes a list of MCCs in the range 0001–1499 and the description for each code.

                   MCC           Description                                           Valid Payment Brand(s)
                   0742          Veterinary Services                                   V, M
                   0763          Agricultural Cooperatives                             V, M
            Figure 2-1. Agricultural Services MCCs
        """)
        data = parse_text(raw)
        assert isinstance(data, MCCData)
        assert len(data.entries) == 2

        vet = data.entries["0742"]
        assert vet.code == "0742"
        assert vet.description == "Veterinary Services"
        assert vet.payment_brands == ["V", "M"]
        assert vet.required_abbreviations == []

        coop = data.entries["0763"]
        assert coop.code == "0763"
        assert coop.description == "Agricultural Cooperatives"
        assert coop.payment_brands == ["V", "M"]

    def test_entry_with_tsys_brand(self) -> None:
        raw = textwrap.dedent("""\
                   MCC           Description                                           Valid Payment Brand(s)
                   3081         NordAir                                   TSYS
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1
        assert data.entries["3081"].payment_brands == ["TSYS"]

    def test_v_only_brand(self) -> None:
        raw = textwrap.dedent("""\
                   MCC           Description                                           Valid Payment Brand(s)
                   3086          Carnival Airlines                         V                      CARNIVAL AIR
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1
        entry = data.entries["3086"]
        assert entry.payment_brands == ["V"]
        assert len(entry.required_abbreviations) == 1
        assert entry.required_abbreviations[0].abbreviation == "CARNIVAL AIR"
        assert entry.required_abbreviations[0].payment_brand is None


class TestParseTextAirlines:
    def test_airline_with_v_and_m_abbreviations(self) -> None:
        raw = textwrap.dedent("""\
                                                              Valid Payment          Required Abbreviation
       MCC          Description
                                                              Brand(s)               (Payment Brand)
                                                                                     UNITED AIR (V)
      3000          United Airlines                           V, M
                                                                                     UNITED (M)
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        entry = data.entries["3000"]
        assert entry.code == "3000"
        assert entry.description == "United Airlines"
        assert entry.payment_brands == ["V", "M"]
        assert len(entry.required_abbreviations) == 2

        v_abbrev = entry.required_abbreviations[0]
        assert v_abbrev.abbreviation == "UNITED AIR"
        assert v_abbrev.payment_brand == "V"

        m_abbrev = entry.required_abbreviations[1]
        assert m_abbrev.abbreviation == "UNITED"
        assert m_abbrev.payment_brand == "M"

    def test_airline_with_same_line_abbreviation(self) -> None:
        raw = textwrap.dedent("""\
       MCC          Description                               Brand(s)               (Payment Brand)
      3004          Dragon Airlines                           V, M                   DRAGONAIR
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        entry = data.entries["3004"]
        assert entry.description == "Dragon Airlines"
        assert len(entry.required_abbreviations) == 1
        assert entry.required_abbreviations[0].abbreviation == "DRAGONAIR"
        assert entry.required_abbreviations[0].payment_brand is None

    def test_multiple_airlines_with_interleaved_abbreviations(self) -> None:
        raw = textwrap.dedent("""\
                                                                                     AIR SEYCH (V)
       3266           Air Seychelles                            V, M
                                                                                     AIR SEYC (M)
                                                                                     AIR PANAMA (V)
       3267           Air Panama International                  V, M
                                                                                     AIR PANA (M)
       3273           Rica Hotels                               TSYS
        """)
        data = parse_text(raw)
        assert len(data.entries) == 3

        seych = data.entries["3266"]
        assert seych.description == "Air Seychelles"
        assert len(seych.required_abbreviations) == 2
        assert seych.required_abbreviations[0].abbreviation == "AIR SEYCH"
        assert seych.required_abbreviations[0].payment_brand == "V"
        assert seych.required_abbreviations[1].abbreviation == "AIR SEYC"
        assert seych.required_abbreviations[1].payment_brand == "M"

        panama = data.entries["3267"]
        assert panama.description == "Air Panama International"
        assert len(panama.required_abbreviations) == 2
        assert panama.required_abbreviations[0].abbreviation == "AIR PANAMA"
        assert panama.required_abbreviations[0].payment_brand == "V"
        assert panama.required_abbreviations[1].abbreviation == "AIR PANA"
        assert panama.required_abbreviations[1].payment_brand == "M"

        rica = data.entries["3273"]
        assert rica.description == "Rica Hotels"
        assert rica.payment_brands == ["TSYS"]
        assert len(rica.required_abbreviations) == 0

    def test_airline_m_only_abbreviation(self) -> None:
        raw = textwrap.dedent("""\
       MCC          Description
       3253         America West                              M                      AMERWEST
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1
        entry = data.entries["3253"]
        assert entry.payment_brands == ["M"]
        assert len(entry.required_abbreviations) == 1
        assert entry.required_abbreviations[0].abbreviation == "AMERWEST"
        assert entry.required_abbreviations[0].payment_brand is None

    def test_airline_with_no_abbreviation(self) -> None:
        raw = textwrap.dedent("""\
       MCC          Description                               Brand(s)
      3066          Southwest Airlines                        V, M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1
        entry = data.entries["3066"]
        assert entry.description == "Southwest Airlines"
        assert len(entry.required_abbreviations) == 0


class TestParseTextMultiLine:
    def test_multiline_description_before_mcc(self) -> None:
        raw = textwrap.dedent("""\
       MCC           Description                                            Valid Payment Brand(s)
                     Insulation, Masonry, Plastering, Stonework and Tile   V, M
       1740
                     Setting Contractors
       1750          Carpentry Contractors                                 V, M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2

        entry = data.entries["1740"]
        assert "Insulation" in entry.description
        assert "Setting Contractors" in entry.description
        assert entry.payment_brands == ["V", "M"]

        carp = data.entries["1750"]
        assert carp.description == "Carpentry Contractors"

    def test_multiline_with_transportation(self) -> None:
        raw = textwrap.dedent("""\
       MCC           Description                                            Valid Payment Brand(s)
       4011          Railroads–Freight                                      V, M
                     Transportation–Suburban and Local Commuter             V, M
        4111
                     Passenger, including Ferries
       4112          Passenger Railways                                     V, M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 3

        rail = data.entries["4011"]
        assert "Railroads–Freight" in rail.description

        commuter = data.entries["4111"]
        assert "Transportation" in commuter.description
        assert "Passenger" in commuter.description
        assert commuter.payment_brands == ["V", "M"]

        pass_rail = data.entries["4112"]
        assert pass_rail.description == "Passenger Railways"

    def test_multiline_airline_description(self) -> None:
        raw = textwrap.dedent("""\
                    Linea Aeropostal Venezolana                                      LAV AIR (V)
       3185                                                   V, M
                    (LAV)                                                            LAV (M)
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        entry = data.entries["3185"]
        assert "Linea Aeropostal Venezolana" in entry.description
        assert "(LAV)" in entry.description
        assert entry.payment_brands == ["V", "M"]
        assert len(entry.required_abbreviations) == 2
        assert entry.required_abbreviations[0].abbreviation == "LAV AIR"
        assert entry.required_abbreviations[0].payment_brand == "V"
        assert entry.required_abbreviations[1].abbreviation == "LAV"
        assert entry.required_abbreviations[1].payment_brand == "M"

    def test_multiline_desc_with_visa_parenthesized_brands(self) -> None:
        raw = textwrap.dedent("""\
                      Wire Transfer Money Orders (V, D, G, X)                 V, M
       4829
                      Money Transfer (M)
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        entry = data.entries["4829"]
        assert "Wire Transfer Money Orders (V, D, G, X)" in entry.description
        assert "Money Transfer (M)" in entry.description
        assert entry.payment_brands == ["V", "M"]

    def test_continuation_only_description(self) -> None:
        raw = textwrap.dedent("""\
       MCC           Description                                            Valid Payment Brand(s)
                     Motor Freight Carriers,Trucking–Local/Long Distance,   V, M
       4214
                     Moving and Storage Companies, Local Delivery
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        entry = data.entries["4214"]
        assert "Motor Freight Carriers" in entry.description
        assert "Moving and Storage Companies" in entry.description
        assert entry.payment_brands == ["V", "M"]


class TestParseTextFullSection:
    def test_airline_car_rental_lodging(self) -> None:
        raw = textwrap.dedent("""\
            MCCs 3000–3299 (Airlines)

                                                                                     UNITED AIR (V)
            3000          United Airlines                           V, M
                                                                                     UNITED (M)
            3004          Dragon Airlines                           V, M                   DRAGONAIR

            Figure 12-1. Airline MCCs

            MCCs 3300–3499 (Car Rental)

                   MCC          Description                                                      Valid Payment Brand(s)
                   3351         Affiliated Auto Rental                                           V, M
                   3352         American International                                           V, M

            Figure 13-1. Car Rental MCCs

            MCCs 3500–3999 (Lodging)

                      MCC               Description                                                     Valid Payment Brand(s)
                      3501              Holiday Inns                                                    V, M
                      3502              Best Western                                                    V, M

            Figure 14-1. Lodging MCCs
        """)
        data = parse_text(raw)
        assert len(data.entries) == 6

        united = data.entries["3000"]
        assert len(united.required_abbreviations) == 2

        dragon = data.entries["3004"]
        assert len(dragon.required_abbreviations) == 1

        affiliated = data.entries["3351"]
        assert affiliated.description == "Affiliated Auto Rental"
        assert len(affiliated.required_abbreviations) == 0

        holiday = data.entries["3501"]
        assert holiday.description == "Holiday Inns"
        assert holiday.payment_brands == ["V", "M"]

        best_western = data.entries["3502"]
        assert best_western.description == "Best Western"
        assert best_western.payment_brands == ["V", "M"]


class TestParseTextEdgeCases:
    def test_pre_abbrev_without_post(self) -> None:
        raw = textwrap.dedent("""\
                                                                                     AIR JAMAICA (V)
       3280           Air Jamaica                               V, M
                                                                                     AIR JAMA (M)
       3281           Air Djibouti                              TSYS
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2

        jamaica = data.entries["3280"]
        assert len(jamaica.required_abbreviations) == 2

        djibouti = data.entries["3281"]
        assert djibouti.payment_brands == ["TSYS"]
        assert len(djibouti.required_abbreviations) == 0

    def test_tsys_only_entry(self) -> None:
        raw = textwrap.dedent("""\
       MCC          Description                               Brand(s)
       4761          Telemarketing of Travel Related Services           TSYS
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1
        assert data.entries["4761"].payment_brands == ["TSYS"]

    def test_car_rental_simple_entries(self) -> None:
        raw = textwrap.dedent("""\
       MCC          Description                                                      Valid Payment Brand(s)
       3351         Affiliated Auto Rental                                           V, M
       3352         American International                                           V, M
       3357         Hertz                                                            V, M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 3
        assert all(e.payment_brands == ["V", "M"] for e in data.entries.values())

    def test_m_only_entry(self) -> None:
        raw = textwrap.dedent("""\
       MCC           Description                                              Valid Payment Brand(s)
       3803          The Wigwam Golf Resort and Spa                           M
       3804          The Diplomat Country Club and Spa                        M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2
        assert data.entries["3803"].payment_brands == ["M"]
        assert data.entries["3804"].payment_brands == ["M"]

    def test_mixed_airlines_with_and_without_abbrev(self) -> None:
        raw = textwrap.dedent("""\
                                                                                     KOREAN AIR (V)
      3082          Korean Airlines                           V, M
                                                                                     KOREAN (M)
                                                                                     AIR AFRIQUE (V)
      3083          Air Afrique                               V, M
                                                                                     AIR AFRIQ (M)
      3084          Eva Airways                               V, M                   EVA AIR
        """)
        data = parse_text(raw)
        assert len(data.entries) == 3

        korean = data.entries["3082"]
        assert len(korean.required_abbreviations) == 2

        afrique = data.entries["3083"]
        assert len(afrique.required_abbreviations) == 2

        eva = data.entries["3084"]
        assert len(eva.required_abbreviations) == 1
        assert eva.required_abbreviations[0].abbreviation == "EVA AIR"
        assert eva.required_abbreviations[0].payment_brand is None

    def test_lodging_mixed_brands(self) -> None:
        raw = textwrap.dedent("""\
          MCC               Description                                              Valid Payment Brand(s)
          3800              Homestead Suites                                         V, M
          3803              The Wigwam Golf Resort and Spa                           M
          3807              Element                                                  V, M
        """)
        data = parse_text(raw)
        assert len(data.entries) == 3
        assert data.entries["3800"].payment_brands == ["V", "M"]
        assert data.entries["3803"].payment_brands == ["M"]
        assert data.entries["3807"].payment_brands == ["V", "M"]

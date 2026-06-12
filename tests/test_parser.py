from __future__ import annotations

import textwrap

from mcc_parser.models import CategoryMCC, CompanyMCC, VisaMCCData
from mcc_parser.parser import (
    _aggregate_sectors,
    _find_segments,
    _is_all_caps,
    _parse_similar_merchants,
    _strip_page_header,
    parse_columns,
    parse_text,
)


class TestIsAllCaps:
    def test_all_caps(self) -> None:
        assert _is_all_caps("UNITED AIRLINES") is True

    def test_mixed_case(self) -> None:
        assert _is_all_caps("Veterinary Services") is False

    def test_with_hyphen(self) -> None:
        assert _is_all_caps("AIR-INDIA") is True

    def test_with_parens(self) -> None:
        assert _is_all_caps("AIR FRANCE") is True

    def test_single_word_caps(self) -> None:
        assert _is_all_caps("DELTA") is True

    def test_single_word_lower(self) -> None:
        assert _is_all_caps("railroads") is False

    def test_no_alpha(self) -> None:
        assert _is_all_caps("12345") is False

    def test_with_apostrophe(self) -> None:
        assert _is_all_caps("C'EST LA VIE") is True


class TestFindSegments:
    def test_single_segment(self) -> None:
        segs = _find_segments("Hello World")
        assert len(segs) == 1
        assert segs[0] == (0, "Hello World")

    def test_two_segments(self) -> None:
        segs = _find_segments("Column1   Column2")
        assert len(segs) == 2
        assert segs[0] == (0, "Column1")
        assert segs[1] == (10, "Column2")

    def test_three_segments(self) -> None:
        line = "Word1   Word2   Word3"
        segs = _find_segments(line)
        assert len(segs) == 3

    def test_leading_spaces(self) -> None:
        segs = _find_segments("         Hello   World")
        assert segs[0] == (9, "Hello")
        assert segs[1][1] == "World"

    def test_empty_string(self) -> None:
        assert _find_segments("") == []


class TestParseColumns:
    def test_description_only(self) -> None:
        line = "         Merchants classified with this MCC are licensed"
        cols = parse_columns(line)
        assert cols["description"] == "Merchants classified with this MCC are licensed"
        assert cols["included"] == ""
        assert cols["similar"] == ""

    def test_all_three_columns(self) -> None:
        line = (
            "         Merchants classified with this MCC provide storage"
            "           Warehousing, Storage –        "
            "4214 – Motor Freight Carriers"
        )
        cols = parse_columns(line)
        assert "Merchants" in cols["description"]
        assert len(cols["included"]) > 0 or len(cols["similar"]) > 0

    def test_similar_only(self) -> None:
        line = "                                                                                                Stores"
        cols = parse_columns(line)
        assert cols["similar"] == "Stores"
        assert cols["description"] == ""
        assert cols["included"] == ""

    def test_included_only(self) -> None:
        line = "                                                                       Pet Clinics"
        cols = parse_columns(line)
        assert cols["included"] == "Pet Clinics"
        assert cols["description"] == ""


class TestParseSimilarMerchants:
    def test_single_entry(self) -> None:
        text = "5995 – Pet Shops, Pet Foods and Supplies Store"
        result = _parse_similar_merchants(text)
        assert len(result) == 1
        assert result[0].code == "5995"
        assert result[0].description == "Pet Shops, Pet Foods and Supplies Store"

    def test_multiple_entries(self) -> None:
        text = "1711 – Heating, Plumbing, and Air 1731 – Electrical Contractors"
        result = _parse_similar_merchants(text)
        assert len(result) == 2
        assert result[0].code == "1711"
        assert result[1].code == "1731"

    def test_empty(self) -> None:
        assert _parse_similar_merchants("") == []
        assert _parse_similar_merchants("   ") == []

    def test_multiline_accumulated(self) -> None:
        text = (
            "5995 – Pet Shops, Pet Foods and Supplies Store "
            "4214 – Motor Freight Carriers and Trucking"
        )
        result = _parse_similar_merchants(text)
        assert len(result) == 2


class TestAggregateSectors:
    def test_simple_list(self) -> None:
        result = _aggregate_sectors(["Harbors", "Yacht Harbors"])
        assert result == ["Harbors", "Yacht Harbors"]

    def test_trailing_dash(self) -> None:
        result = _aggregate_sectors(["Building Contractors –", "Residential, Commercial"])
        assert result == ["Building Contractors – Residential, Commercial"]

    def test_trailing_comma(self) -> None:
        result = _aggregate_sectors(["Materials – Cleaning,", "Polishing, Sanitation"])
        assert result == ["Materials – Cleaning, Polishing, Sanitation"]

    def test_continuation_word(self) -> None:
        result = _aggregate_sectors(["Hardware, Equipment and", "Supplies"])
        assert result == ["Hardware, Equipment and Supplies"]

    def test_no_join(self) -> None:
        result = _aggregate_sectors(["Harbors", "Yacht Harbors"])
        assert result == ["Harbors", "Yacht Harbors"]



    def test_empty(self) -> None:
        assert _aggregate_sectors([]) == []


class TestParseText:
    def test_simple_category(self) -> None:
        raw = textwrap.dedent("""\
            Section 2: Merchant Category Code Listing
            MCCs are listed in numeric order.

            April 2026                                            VISA PUBLIC                                                       25
             Merchant Data Standards Manual                                                                        Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description                              Included in this MCC             Similar Merchants

            0742     Veterinary Services

                     Merchants classified with this MCC are licensed               Animal Doctors,           5995 – Pet Shops, Pet Foods and
                     practitioners of veterinary medicine, dentistry, or           Pet Hospitals             Supplies Store
                     surgery. This MCC includes medical practitioners of
                                                                               Pet Clinics
                     pets (e.g., dogs, cats), livestock (e.g., cattle, horses,
                     sheep, hogs, goats, poultry), and large or exotic             Services – Veterinary
                     animals.

            April 2026                                            VISA PUBLIC                                                       26
             Merchant Data Standards Manual                                                                        Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description                              Included in this MCC             Similar Merchants

            0763     Agricultural Co-operatives

                     Merchants classified with this MCC provide farm               Farm Management           0780 – Landscaping Services
                     operations.
        """)
        data = parse_text(raw)
        assert isinstance(data, VisaMCCData)
        assert len(data.entries) == 2

        vet = data.entries["0742"]
        assert isinstance(vet, CategoryMCC)
        assert vet.code == "0742"
        assert vet.title == "Veterinary Services"
        assert "licensed practitioners" in vet.description
        assert "Animal Doctors" in ", ".join(vet.included_sectors)
        assert len(vet.similar_merchants) >= 1
        assert vet.similar_merchants[0].code == "5995"

        ag = data.entries["0763"]
        assert isinstance(ag, CategoryMCC)
        assert ag.code == "0763"

    def test_company_with_label(self) -> None:
        raw = textwrap.dedent("""\
            Section 2: Merchant Category Code Listing

            April 2026                                        VISA PUBLIC                                                            29
             Merchant Data Standards Manual                                       Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description     Included in this MCC     Similar Merchants

            3000     UNITED AIRLINES                            UNITED AIR
            3001     AMERICAN AIRLINES                          AMERICAN AIR
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2

        ua = data.entries["3000"]
        assert isinstance(ua, CompanyMCC)
        assert ua.code == "3000"
        assert ua.merchant_name == "UNITED AIRLINES"
        assert ua.merchant_label == "UNITED AIR"

        aa = data.entries["3001"]
        assert isinstance(aa, CompanyMCC)
        assert aa.code == "3001"
        assert aa.merchant_label == "AMERICAN AIR"

    def test_company_without_label(self) -> None:
        raw = textwrap.dedent("""\
            Section 2: Merchant Category Code Listing

            April 2026                                        VISA PUBLIC                                                            29
             Merchant Data Standards Manual                                       Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description     Included in this MCC     Similar Merchants

            3351     AFFILIATED AUTO RENTAL

            3352     AMERICAN INTL RENT-A-CAR
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2

        c1 = data.entries["3351"]
        assert isinstance(c1, CompanyMCC)
        assert c1.code == "3351"
        assert c1.merchant_name == "AFFILIATED AUTO RENTAL"
        assert c1.merchant_label is None

    def test_page_break_continuation(self) -> None:
        raw = textwrap.dedent("""\
            Section 2: Merchant Category Code Listing

            April 2026                                        VISA PUBLIC                                                       52
             Merchant Data Standards Manual                                       Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description                              Included in this MCC                 Similar Merchants

            4829     Money Transfer



            April 2026                                                         VISA PUBLIC                                                                53
             Merchant Data Standards Manual                                                                            Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description                              Included in this MCC                 Similar Merchants

                     Merchants classified with this MCC allow customers            Wire Transfer                 4821– Telegraph Services
                     to transfer funds via an electronic funds transfer.
        """)
        data = parse_text(raw)
        assert len(data.entries) == 1

        mt = data.entries["4829"]
        assert isinstance(mt, CategoryMCC)
        assert mt.code == "4829"
        assert mt.title == "Money Transfer"
        assert "allow customers" in mt.description
        assert "Wire Transfer" in mt.included_sectors
        assert len(mt.similar_merchants) >= 1

    def test_mixed_formats(self) -> None:
        raw = textwrap.dedent("""\
            Section 2: Merchant Category Code Listing

            April 2026                                        VISA PUBLIC                                                            29
             Merchant Data Standards Manual                                       Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description     Included in this MCC     Similar Merchants

            3000     UNITED AIRLINES                            UNITED AIR

            April 2026                                         VISA PUBLIC                                                    30
             Merchant Data Standards Manual                                       Section 2: Merchant Category Code Listing

                                        MCC Title/
            MCC                       MCC Description     Included in this MCC     Similar Merchants

            4011     Railroads

                     Merchants classified with this MCC are railroads     Freight – Railroad        4112 – Passenger Railways
                     engaged in freight transport operations.
        """)
        data = parse_text(raw)
        assert len(data.entries) == 2

        ua = data.entries["3000"]
        assert isinstance(ua, CompanyMCC)
        assert ua.code == "3000"

        rr = data.entries["4011"]
        assert isinstance(rr, CategoryMCC)
        assert rr.code == "4011"
        assert "railroads" in rr.description


class TestStripPageHeader:
    def test_standard_header(self) -> None:
        lines = [
            "April 2026                         VISA PUBLIC 25",
            "Merchant Data Standards Manual     Section 2: Merchant Category Code Listing",
            "",
            "",
            "                            MCC Title/",
            "MCC                       MCC Description           Included in this MCC   Similar Merchants",
            "",
            "0742     Veterinary Services",
        ]
        result = _strip_page_header(lines)
        assert result == ["0742     Veterinary Services"]

    def test_company_header(self) -> None:
        lines = [
            "April 2026                         VISA PUBLIC 29",
            "Merchant Data Standards Manual     Section 2: Merchant Category Code Listing",
            "",
            "MCC      Merchant Name                              Required Name",
            "",
            "3000     UNITED AIRLINES                            UNITED AIR",
        ]
        result = _strip_page_header(lines)
        assert result == ["3000     UNITED AIRLINES                            UNITED AIR"]

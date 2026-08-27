import datetime
import os
import sys
import unittest

import mock

sys.path.insert(0, os.path.abspath("."))

from MambuPy.api import mambuholiday
from MambuPy.api.vos import MambuHoliday
from MambuPy.mambuutil import MambuPyError


HOLIDAYS = b"""{
"holidays": [
  {"encodedKey": "abc123",
   "id": 1,
   "name": "New Year's Day",
   "date": "2026-01-01",
   "isAnnuallyRecurring": true,
   "creationDate": "2025-12-01T13:37:50+03:00"}],
"nonWorkingDays": ["SATURDAY", "SUNDAY"]}
"""


def holidays_instance():
    """A MambuHolidays with a mocked connector, built as Mambu answers."""
    mh = mambuholiday.MambuHolidays(connector=mock.Mock())
    mh._connector.mambu_organization_get_holidays.return_value = HOLIDAYS
    mh._hydrate(HOLIDAYS)

    return mh


class MambuHolidays(unittest.TestCase):
    def test_implements_interfaces(self):
        mh = holidays_instance()
        self.assertTrue(isinstance(mh, mambuholiday.MambuStruct))

    def test_has_properties(self):
        mh = holidays_instance()
        self.assertEqual(mh._vos, [("holidays", "MambuHoliday")])
        self.assertEqual(
            mh._accepted_non_working_days,
            ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY",
             "SUNDAY"],
        )

    @mock.patch("MambuPy.api.mambuholiday.MambuConnectorREST")
    def test___init__(self, mock_connector_rest):
        mh = mambuholiday.MambuHolidays(user="myuser", pwd="mypwd", url="myurl")

        mock_connector_rest.assert_called_with(
            user="myuser", pwd="mypwd", url="myurl")
        self.assertEqual(mh._connector, mock_connector_rest.return_value)

        connector = mock.Mock()
        mh = mambuholiday.MambuHolidays(connector=connector)

        self.assertEqual(mh._connector, connector)

    def test___repr__(self):
        mh = holidays_instance()
        self.assertEqual(
            repr(mh),
            "MambuHolidays - holidays: 1, nonWorkingDays: ['SATURDAY', 'SUNDAY']")

        mh = mambuholiday.MambuHolidays(connector=mock.Mock())
        mh._attrs = {}
        self.assertEqual(repr(mh), "MambuHolidays - {}")

    @mock.patch("MambuPy.api.mambuholiday.MambuConnectorREST")
    def test_get(self, mock_connector_rest):
        mock_connector = mock_connector_rest.return_value
        mock_connector.mambu_organization_get_holidays.return_value = HOLIDAYS

        mh = mambuholiday.MambuHolidays.get(
            user="myuser", pwd="mypwd", url="myurl")

        mock_connector_rest.assert_called_with(
            user="myuser", pwd="mypwd", url="myurl")
        mock_connector.mambu_organization_get_holidays.assert_called_with()

        self.assertEqual(mh.nonWorkingDays, ["SATURDAY", "SUNDAY"])
        self.assertEqual(len(mh.holidays), 1)
        self.assertEqual(mh.holidays[0].__class__.__name__, "MambuHoliday")
        self.assertEqual(mh.holidays[0]["id"], 1)
        self.assertEqual(mh.holidays[0]["name"], "New Year's Day")
        self.assertEqual(mh.holidays[0]["isAnnuallyRecurring"], True)
        self.assertEqual(
            mh.holidays[0]["date"], datetime.datetime(2026, 1, 1, 0, 0))

    def test_refresh(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_get_holidays.return_value = b"""{
        "holidays": [], "nonWorkingDays": ["SUNDAY"]}"""

        mh.refresh()

        self.assertEqual(mh.nonWorkingDays, ["SUNDAY"])
        self.assertEqual(mh.holidays, [])

    def test_update(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_update_holidays.return_value = HOLIDAYS

        mh.holidays[0]["name"] = "First of January"
        mh.update()

        sent = mh._connector.mambu_organization_update_holidays.call_args[0][0]
        self.assertEqual(sent["nonWorkingDays"], ["SATURDAY", "SUNDAY"])
        self.assertEqual(sent["holidays"][0]["name"], "First of January")
        # dates go back as dates, datetimes on their original offset
        self.assertEqual(sent["holidays"][0]["date"], "2026-01-01")
        self.assertEqual(
            sent["holidays"][0]["creationDate"], "2025-12-01T13:37:50+03:00")

        # the configuration is rebuilt from the response
        self.assertEqual(mh.holidays[0].__class__.__name__, "MambuHoliday")
        self.assertTrue(
            isinstance(mh.holidays[0]["date"], datetime.datetime))

    def test_update_restores_attrs_on_error(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_update_holidays.side_effect = Exception(
            "Mambu says no")

        with self.assertRaisesRegex(Exception, r"^Mambu says no$"):
            mh.update()

        self.assertEqual(mh.holidays[0].__class__.__name__, "MambuHoliday")
        self.assertTrue(
            isinstance(mh.holidays[0]["date"], datetime.datetime))

    def test_get_non_working_days(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_get_non_working_days.return_value = b"""{
        "nonWorkingDays": ["SUNDAY"]}"""

        non_working_days = mh.get_non_working_days()

        mh._connector.mambu_organization_get_non_working_days.assert_called_with()
        self.assertEqual(non_working_days, ["SUNDAY"])
        self.assertEqual(mh.nonWorkingDays, ["SUNDAY"])

    def test_update_non_working_days(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_update_non_working_days.return_value = b"""{
        "nonWorkingDays": ["SUNDAY"]}"""

        mh.update_non_working_days(["SUNDAY"])

        mh._connector.mambu_organization_update_non_working_days.assert_called_with(
            ["SUNDAY"])
        self.assertEqual(mh.nonWorkingDays, ["SUNDAY"])

    def test_update_non_working_days_defaults_to_current(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_update_non_working_days.return_value = b"""{
        "nonWorkingDays": ["SATURDAY", "SUNDAY"]}"""

        mh.update_non_working_days()

        mh._connector.mambu_organization_update_non_working_days.assert_called_with(
            ["SATURDAY", "SUNDAY"])

    def test_update_non_working_days_invalid_day(self):
        mh = holidays_instance()

        with self.assertRaisesRegex(
                MambuPyError,
                r"^day CANDAY not in allowed _accepted_non_working_days: "):
            mh.update_non_working_days(["CANDAY"])

        mh._connector.mambu_organization_update_non_working_days.assert_not_called()

    def test_get_holiday(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_get_holiday.return_value = b"""{
        "encodedKey": "abc123", "id": 1, "name": "New Year's Day",
        "date": "2026-01-01", "isAnnuallyRecurring": true}"""

        holiday = mh.get_holiday("1")

        mh._connector.mambu_organization_get_holiday.assert_called_with("1")
        self.assertEqual(holiday.__class__.__name__, "MambuHoliday")
        self.assertEqual(holiday["id"], 1)
        self.assertEqual(holiday["date"], datetime.datetime(2026, 1, 1, 0, 0))

    def test_add_holidays(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_create_holidays.return_value = b"""[
        {"encodedKey": "def456", "id": 2, "name": "Labour Day",
         "date": "2026-05-01", "isAnnuallyRecurring": true}]"""

        holiday = MambuHoliday(
            **{"name": "Labour Day", "date": "2026-05-01",
               "isAnnuallyRecurring": True})
        holiday._tzattrs = {"date": "2026-05-01"}
        holiday._convertDict2Attrs()

        created = mh.add_holidays([holiday])

        sent = mh._connector.mambu_organization_create_holidays.call_args[0][0]
        self.assertEqual(
            sent,
            [{"name": "Labour Day", "date": "2026-05-01",
              "isAnnuallyRecurring": "true"}])

        # the holidays given are serialized on a copy, not mutated
        self.assertTrue(isinstance(holiday["date"], datetime.datetime))

        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].__class__.__name__, "MambuHoliday")
        self.assertEqual(created[0]["id"], 2)
        self.assertEqual(created[0]["date"], datetime.datetime(2026, 5, 1, 0, 0))

        # the configuration is refreshed from Mambu
        mh._connector.mambu_organization_get_holidays.assert_called_with()

    def test_delete_holiday(self):
        mh = holidays_instance()
        mh._connector.mambu_organization_get_holidays.return_value = b"""{
        "holidays": [], "nonWorkingDays": ["SATURDAY", "SUNDAY"]}"""

        mh.delete_holiday("1")

        mh._connector.mambu_organization_delete_holiday.assert_called_with("1")
        # the configuration is refreshed from Mambu
        self.assertEqual(mh.holidays, [])


if __name__ == "__main__":
    unittest.main()

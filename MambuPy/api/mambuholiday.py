"""MambuHolidays: the holidays configuration of the organization.

.. autosummary::
   :nosignatures:
   :toctree: _autosummary
"""

import copy

import orjson

from .connector.rest import MambuConnectorREST
from .mambustruct import MambuStruct
from .vos import MambuHoliday
from MambuPy.mambuutil import MambuPyError


class MambuHolidays(MambuStruct):
    """The holidays of the organization.

    Holds the general holidays, a list of
    :py:obj:`MambuPy.api.vos.MambuHoliday`, and the non-working days of the
    week: the two halves of Mambu's organization wide holidays configuration.

    This is not a :py:obj:`MambuPy.api.entities.MambuEntity`, because Mambu
    does not expose the holidays as one: there is a single configuration for
    the whole organization, with no id to get one by, nothing to list and
    nothing to search. What it does offer is adding and removing single
    holidays, given here as methods over the configuration they belong to.

    Getting the configuration is the usual entry point::

      holidays = MambuHolidays.get()

    Operating single holidays doesn't need it, an instance with no data is
    enough to reach Mambu::

      holiday = MambuHolidays().get_holiday("1")

    Mambu processes holidays asynchronously: a write answers before the change
    is fully applied, and any holidays operation sent while a previous one is
    still running is rejected with errorCode 3633, ANOTHER_TASK_IN_PROGRESS.
    The error is transient, it only means Mambu is still busy, and MambuPy does
    not retry on its own: whether and when to try again is left to the caller.
    Seen on a sandbox tenant, where a delete issued right after a create needed
    around thirty seconds of waiting before it went through.
    """

    _connector = None
    """Default connector (REST)"""

    _vos = [("holidays", "MambuHoliday")]
    """2-tuples of elements and Value Objects"""

    _accepted_non_working_days = [
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
        "SUNDAY",
    ]
    """days of the week accepted by Mambu as non-working days"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "connector" not in kwargs:
            self._connector = MambuConnectorREST(**kwargs)
        else:
            self._connector = kwargs["connector"]

    def __repr__(self):
        """Prints class, number of holidays and the non-working days"""
        try:
            return self.__class__.__name__ + " - holidays: %s, nonWorkingDays: %s" % (
                len(self._attrs["holidays"]),
                self._attrs["nonWorkingDays"],
            )
        except Exception:
            return super().__repr__()

    @staticmethod
    def _build_holiday(attrs):
        """Builds a MambuHoliday from the attrs of a Mambu response.

        Args:
          attrs (dict): the values of a single holiday.

        Returns:
          instance of :py:obj:`MambuPy.api.vos.MambuHoliday`
        """
        holiday = MambuHoliday(**attrs)
        holiday._tzattrs = copy.deepcopy(attrs)
        holiday._convertDict2Attrs()

        return holiday

    def _hydrate(self, resp):
        """Builds the holidays configuration from a Mambu response.

        Args:
          resp (bytes): a Mambu response holding a holidays configuration.
        """
        self._attrs = dict(orjson.loads(resp.decode()))
        self._tzattrs = dict(orjson.loads(resp.decode()))
        self._convertDict2Attrs()
        self._extractVOs()

    @classmethod
    def get(cls, **kwargs):
        """get the holidays of the organization.

        Args:
          kwargs (dict): keyword arguments for this method.
                         May include a user, pwd and url to connect to Mambu.

        Returns:
          instance of MambuHolidays with data from Mambu
        """
        connector = MambuConnectorREST(**kwargs)
        instance = cls(connector=connector)
        instance._hydrate(connector.mambu_organization_get_holidays())

        return instance

    def refresh(self, **kwargs):
        """get again the holidays of the organization.

        Updates _attrs with responded data, losing any local change.
        """
        self._hydrate(self._connector.mambu_organization_get_holidays())

    def update(self, **kwargs):
        """Request to update the holidays of the organization.

        Mambu replaces the whole configuration with what is sent, so the
        complete set of holidays and non-working days is written, not just
        the modified ones: dropping a holiday from the list deletes it.

        kwargs (dict): keyword arguments for this method.

        Raises:
          `MambuError`: errorCode 3633, ANOTHER_TASK_IN_PROGRESS, if Mambu is
                        still processing a previous holidays operation. It is
                        transient, retrying is up to the caller.
        """
        self._updateVOs()
        self._serializeFields()
        try:
            resp = self._connector.mambu_organization_update_holidays(
                copy.deepcopy(self._attrs)
            )
        finally:
            self._convertDict2Attrs()
            self._extractVOs()

        self._hydrate(resp)

    def get_non_working_days(self, **kwargs):
        """get the non-working days of the week of the organization.

        Updates nonWorkingDays with responded data.

        Returns:
          list of str, the days of the week on which the organization does
          not operate
        """
        resp = self._connector.mambu_organization_get_non_working_days()
        self._attrs["nonWorkingDays"] = orjson.loads(resp.decode())["nonWorkingDays"]

        return self._attrs["nonWorkingDays"]

    def update_non_working_days(self, nonWorkingDays=None, **kwargs):
        """Request to update the non-working days of the week.

        Mambu replaces the whole set with the days sent.

        Args:
          nonWorkingDays (list of str): days of the week on which the
                         organization does not operate. Defaults to the days
                         currently held by this configuration.

        Raises:
          `MambuPyError`: if a day is not in _accepted_non_working_days
          `MambuError`: errorCode 3633, ANOTHER_TASK_IN_PROGRESS, if Mambu is
                        still processing a previous holidays operation. It is
                        transient, retrying is up to the caller.
        """
        if nonWorkingDays is None:
            nonWorkingDays = self._attrs.get("nonWorkingDays", [])

        for day in nonWorkingDays:
            if day not in self._accepted_non_working_days:
                raise MambuPyError(
                    "day {} not in allowed _accepted_non_working_days: {}".format(
                        day, self._accepted_non_working_days
                    )
                )

        resp = self._connector.mambu_organization_update_non_working_days(
            list(nonWorkingDays)
        )
        self._attrs["nonWorkingDays"] = orjson.loads(resp.decode())["nonWorkingDays"]

    def get_holiday(self, holidayid, **kwargs):
        """get a single general holiday, identified by its holidayid.

        Args:
          holidayid (str): the id or encoded key of the holiday

        Returns:
          instance of :py:obj:`MambuPy.api.vos.MambuHoliday` with data from
          Mambu
        """
        resp = self._connector.mambu_organization_get_holiday(holidayid)

        return self._build_holiday(dict(orjson.loads(resp.decode())))

    def add_holidays(self, holidays, **kwargs):
        """Request to add general holidays to the organization.

        Mambu creates them all in a single request, adding them to the ones
        already configured, unlike `update`, which replaces everything.

        The holidays given are serialized on a copy, so the caller's objects
        keep their datetimes instead of being turned into strings.

        Args:
          holidays (list of :py:obj:`MambuPy.api.vos.MambuHoliday`): the
                   holidays to create.

        Returns:
          list of :py:obj:`MambuPy.api.vos.MambuHoliday`, the created holidays
          as Mambu returned them

        Raises:
          `MambuError`: errorCode 3633, ANOTHER_TASK_IN_PROGRESS, if Mambu is
                        still processing a previous holidays operation. It is
                        transient, retrying is up to the caller.
        """
        payload = []
        for holiday in holidays:
            serialized = copy.deepcopy(holiday)
            serialized._serializeFields()
            payload.append(serialized._attrs)

        resp = self._connector.mambu_organization_create_holidays(payload)
        created = [
            self._build_holiday(holiday) for holiday in orjson.loads(resp.decode())
        ]

        self.refresh()

        return created

    def delete_holiday(self, holidayid, **kwargs):
        """Request to delete a general holiday of the organization.

        Args:
          holidayid (str): the id of the holiday to be deleted. Mambu does not
                    accept an encoded key here.

        Raises:
          `MambuError`: errorCode 3633, ANOTHER_TASK_IN_PROGRESS, if Mambu is
                        still processing a previous holidays operation. Right
                        after adding a holiday this is the expected answer for
                        a while. It is transient, retrying is up to the caller.
        """
        self._connector.mambu_organization_delete_holiday(holidayid)

        self.refresh()

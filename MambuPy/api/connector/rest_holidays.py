"""Holidays endpoints for the REST connector.

.. autosummary::
   :nosignatures:
   :toctree: _autosummary
"""


class MambuConnectorRESTHolidays:
    """Holidays endpoints of the organization.

    A mixin, not a connector of its own: it builds the URLs and leans on the
    request machinery of
    :py:obj:`MambuPy.api.connector.rest.MambuConnectorREST`, the class that
    mixes it in.
    """

    def mambu_organization_get_holidays(self):
        """Retrieves the holidays of the organization.

        Both the general holidays and the non-working days of the week.

        Returns:
          response content (str json {})
        """
        url = "https://{}/api/organization/holidays".format(self._tenant)

        return self._request("GET", url)

    def mambu_organization_update_holidays(self, holidays):
        """Updates the holidays of the organization

        Mambu replaces the whole configuration with the one given, so the
        complete set of holidays and non-working days must be sent, not just
        the modified ones.

        Mambu processes holidays asynchronously: this fails with errorCode
        3633, ANOTHER_TASK_IN_PROGRESS, while a previous holidays operation
        is still running. The error is transient and is not retried here.

        Args:
          holidays (dict): holidays of the organization, complying with
                   Mambu's schema

        Returns:
          response content (str json {})
        """
        url = "https://{}/api/organization/holidays".format(self._tenant)

        return self._request("PUT", url, data=holidays)

    def mambu_organization_get_non_working_days(self):
        """Retrieves the non-working days of the week of the organization.

        Returns:
          response content (str json {})
        """
        url = "https://{}/api/organization/holidays/nonworkingdays".format(self._tenant)

        return self._request("GET", url)

    def mambu_organization_update_non_working_days(self, nonWorkingDays):
        """Updates the non-working days of the week of the organization

        Mambu replaces the whole set with the days given.

        Mambu processes holidays asynchronously: this fails with errorCode
        3633, ANOTHER_TASK_IN_PROGRESS, while a previous holidays operation
        is still running. The error is transient and is not retried here.

        Args:
          nonWorkingDays (list of str): days of the week on which the
                         organization does not operate

        Returns:
          response content (str json {})
        """
        url = "https://{}/api/organization/holidays/nonworkingdays".format(self._tenant)
        data = {"nonWorkingDays": nonWorkingDays}

        return self._request("PUT", url, data=data)

    def mambu_organization_create_holidays(self, holidays):
        """Creates general holidays for the organization

        Mambu adds them to the ones already configured, all in a single
        request.

        Mambu processes holidays asynchronously: this fails with errorCode
        3633, ANOTHER_TASK_IN_PROGRESS, while a previous holidays operation
        is still running. The error is transient and is not retried here.

        Args:
          holidays (list of dict): the holidays to create, complying with
                   Mambu's schema

        Returns:
          response content (str json [])
        """
        url = "https://{}/api/organization/holidays/general".format(self._tenant)

        return self._request("POST", url, data=holidays)

    def mambu_organization_get_holiday(self, holidayid):
        """Retrieves a single general holiday of the organization.

        Args:
          holidayid (str): the id or encoded key of the holiday

        Returns:
          response content (str json {})
        """
        url = "https://{}/api/organization/holidays/general/{}".format(
            self._tenant, holidayid
        )

        return self._request("GET", url)

    def mambu_organization_delete_holiday(self, holidayid):
        """Deletes a general holiday of the organization

        Mambu processes holidays asynchronously: this fails with errorCode
        3633, ANOTHER_TASK_IN_PROGRESS, while a previous holidays operation
        is still running. The error is transient and is not retried here.

        Args:
          holidayid (str): the id of the holiday to be deleted
        """
        url = "https://{}/api/organization/holidays/general/{}".format(
            self._tenant, holidayid
        )

        return self._request("DELETE", url)

"""
Forth CRM API Client
Wraps the Forth CRM REST API (https://api.forthcrm.com/v1)
Based on documentation at https://developer.setforth.com/api/forth-crm
"""

import os
import json
import urllib.request
import urllib.parse
import urllib.error
from typing import Any, Optional


class ForthCRMError(Exception):
    def __init__(self, status_code: int, message: str, details: Any = None):
        self.status_code = status_code
        self.message = message
        self.details = details
        super().__init__(f"[{status_code}] {message}")


class ForthCRMClient:
    """Client for the Forth CRM API."""

    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or os.environ.get("FORTH_API_KEY", "")
        self.base_url = (base_url or os.environ.get("FORTH_BASE_URL", "https://api.forthcrm.com")).rstrip("/")
        self.api_version = "v1"

    @property
    def _base(self):
        return f"{self.base_url}/{self.api_version}"

    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Api-Key": self.api_key,
        }

    def _request(self, method: str, path: str, body: dict = None, params: dict = None) -> dict:
        """Make an HTTP request to the Forth CRM API."""
        url = f"{self._base}{path}"
        if params:
            filtered = {k: v for k, v in params.items() if v is not None}
            if filtered:
                url += "?" + urllib.parse.urlencode(filtered)

        data = json.dumps(body).encode("utf-8") if body else None
        req = urllib.request.Request(url, data=data, headers=self._headers(), method=method)

        try:
            with urllib.request.urlopen(req) as resp:
                resp_body = resp.read().decode("utf-8")
                if resp_body:
                    return json.loads(resp_body)
                return {"status": "ok", "http_status": resp.status}
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            try:
                details = json.loads(error_body)
            except json.JSONDecodeError:
                details = error_body
            raise ForthCRMError(e.code, str(e.reason), details)
        except urllib.error.URLError as e:
            raise ForthCRMError(0, f"Connection error: {str(e.reason)}")

    # ══════════════════════════════════════════════════════════
    #  CONTACTS
    # ══════════════════════════════════════════════════════════

    def create_contact(self, contact_data: dict) -> dict:
        """Create a new contact record."""
        return self._request("POST", "/contacts", body=contact_data)

    def get_contact(self, contact_id: int) -> dict:
        """Get a contact by ID."""
        return self._request("GET", f"/contacts/{contact_id}")

    def update_contact(self, contact_id: int, contact_data: dict) -> dict:
        """Update a contact record."""
        return self._request("PUT", f"/contacts/{contact_id}", body=contact_data)

    def delete_contact(self, contact_id: int) -> dict:
        """Delete a contact."""
        return self._request("DELETE", f"/contacts/{contact_id}")

    def search_contacts(self, term: str, search_type: str = "All", field: str = None) -> dict:
        """Search contacts by term. type: All, Enrolled, Settlement. Optional field filter."""
        params = {"type": search_type, "term": term}
        if field:
            params["field"] = field
        return self._request("GET", "/contacts/search", params=params)

    def list_deleted_contacts(self) -> dict:
        """List deleted contacts."""
        return self._request("GET", "/contacts/deleted")

    def restore_deleted_contact(self, contact_id: int) -> dict:
        """Restore a deleted contact."""
        return self._request("POST", f"/contacts/{contact_id}/restore")

    def delink_coapplicant(self, contact_id: int) -> dict:
        """Delink co-applicant from a contact."""
        return self._request("POST", f"/contacts/{contact_id}/delink-coapplicant")

    def get_history_feed(self, contact_id: int) -> dict:
        """Get history feed for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/history")

    # ── Contact Lists ────────────────────────────────────────

    def get_all_contact_fields(self) -> dict:
        """Get all available contact fields."""
        return self._request("GET", "/contacts/fields")

    def get_contacts_in_list(self, list_id: int) -> dict:
        """Get all contacts in a specific list."""
        return self._request("GET", f"/contacts/list/{list_id}")

    def download_contact_list(self, list_id: int, delivery_config: dict) -> dict:
        """Download a contact list (via email or SFTP)."""
        return self._request("POST", "/contacts/list", body={"listId": list_id, **delivery_config})

    # ══════════════════════════════════════════════════════════
    #  ALERTS
    # ══════════════════════════════════════════════════════════

    def get_all_alerts(self, contact_id: int) -> dict:
        """Get all alerts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/alerts")

    def create_alert(self, contact_id: int, alert_data: dict) -> dict:
        """Create an alert on a contact."""
        return self._request("POST", f"/contacts/{contact_id}/alerts", body=alert_data)

    def update_alert(self, contact_id: int, alert_id: int, alert_data: dict) -> dict:
        """Update an alert."""
        return self._request("PUT", f"/contacts/{contact_id}/alerts/{alert_id}", body=alert_data)

    def delete_alert(self, contact_id: int, alert_id: int) -> dict:
        """Delete an alert."""
        return self._request("DELETE", f"/contacts/{contact_id}/alerts/{alert_id}")

    # ══════════════════════════════════════════════════════════
    #  NOTES
    # ══════════════════════════════════════════════════════════

    def get_all_notes(self, contact_id: int) -> dict:
        """Get all notes for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/notes")

    def create_note(self, contact_id: int, note_data: dict) -> dict:
        """Create a note on a contact."""
        return self._request("POST", f"/contacts/{contact_id}/notes", body=note_data)

    def update_note(self, contact_id: int, note_id: int, note_data: dict) -> dict:
        """Update a note."""
        return self._request("PUT", f"/contacts/{contact_id}/notes/{note_id}", body=note_data)

    def delete_note(self, contact_id: int, note_id: int) -> dict:
        """Delete a note."""
        return self._request("DELETE", f"/contacts/{contact_id}/notes/{note_id}")

    # ══════════════════════════════════════════════════════════
    #  COMMUNICATION
    # ══════════════════════════════════════════════════════════

    def send_email(self, contact_id: int, email_data: dict) -> dict:
        """Send email to a contact."""
        return self._request("POST", f"/contacts/{contact_id}/email", body=email_data)

    def send_sms(self, contact_id: int, sms_data: dict) -> dict:
        """Send SMS to a contact."""
        return self._request("POST", f"/contacts/{contact_id}/sms/send", body=sms_data)

    def get_sms_records(self, contact_id: int) -> dict:
        """Get all SMS records for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/sms")

    def create_sms_log(self, contact_id: int, sms_data: dict) -> dict:
        """Create an SMS log entry."""
        return self._request("POST", f"/contacts/{contact_id}/sms", body=sms_data)

    def send_external_form(self, contact_id: int, form_data: dict) -> dict:
        """Send an external form request to a contact."""
        return self._request("POST", f"/contacts/{contact_id}/external-form", body=form_data)

    # ══════════════════════════════════════════════════════════
    #  DEBTS
    # ══════════════════════════════════════════════════════════

    def create_debt(self, contact_id: int, debt_data: dict) -> dict:
        """Create a debt record."""
        return self._request("POST", f"/contacts/{contact_id}/debts", body=debt_data)

    def get_debt(self, debt_id: int) -> dict:
        """Get a debt by ID."""
        return self._request("GET", f"/debts/{debt_id}")

    def update_debt(self, debt_id: int, debt_data: dict) -> dict:
        """Update a debt record."""
        return self._request("PUT", f"/debts/{debt_id}", body=debt_data)

    def delete_debt(self, debt_id: int) -> dict:
        """Delete a debt."""
        return self._request("DELETE", f"/debts/{debt_id}")

    def get_contact_debts(self, contact_id: int) -> dict:
        """Get all debts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/debts")

    def get_enrolled_debts(self, contact_id: int) -> dict:
        """Get enrolled debts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/debts/enrolled")

    def get_unenrolled_debts(self, contact_id: int) -> dict:
        """Get unenrolled debts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/debts/unenrolled")

    def get_settled_debts(self, contact_id: int) -> dict:
        """Get settled debts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/debts/settled")

    def get_unsettled_debts(self, contact_id: int) -> dict:
        """Get unsettled debts for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/debts/unsettled")

    def update_debt_type(self, debt_id: int, type_data: dict) -> dict:
        """Update a debt's type."""
        return self._request("PUT", f"/debts/{debt_id}/type", body=type_data)

    def get_debt_documents(self, debt_id: int) -> dict:
        """Get documents attached to a debt."""
        return self._request("GET", f"/debts/{debt_id}/documents")

    # ── Debt Notes ───────────────────────────────────────────

    def get_debt_notes(self, debt_id: int) -> dict:
        """Get all notes on a debt."""
        return self._request("GET", f"/debts/{debt_id}/notes")

    def create_debt_note(self, debt_id: int, note_data: dict) -> dict:
        """Create a note on a debt."""
        return self._request("POST", f"/debts/{debt_id}/notes", body=note_data)

    def update_debt_note(self, debt_id: int, note_id: int, note_data: dict) -> dict:
        """Update a debt note."""
        return self._request("PUT", f"/debts/{debt_id}/notes/{note_id}", body=note_data)

    def delete_debt_note(self, debt_id: int, note_id: int) -> dict:
        """Delete a debt note."""
        return self._request("DELETE", f"/debts/{debt_id}/notes/{note_id}")

    # ── Debt Tasks ───────────────────────────────────────────

    def get_debt_tasks(self, debt_id: int) -> dict:
        """Get tasks on a debt."""
        return self._request("GET", f"/debts/{debt_id}/tasks")

    def create_debt_task(self, debt_id: int, task_data: dict) -> dict:
        """Create a task on a debt."""
        return self._request("POST", f"/debts/{debt_id}/tasks", body=task_data)

    def update_debt_task(self, debt_id: int, task_id: int, task_data: dict) -> dict:
        """Update a debt task."""
        return self._request("PUT", f"/debts/{debt_id}/tasks/{task_id}", body=task_data)

    def delete_debt_task(self, debt_id: int, task_id: int) -> dict:
        """Delete a debt task."""
        return self._request("DELETE", f"/debts/{debt_id}/tasks/{task_id}")

    # ══════════════════════════════════════════════════════════
    #  DOCUMENTS
    # ══════════════════════════════════════════════════════════

    def get_contact_documents(self, contact_id: int) -> dict:
        """Get all documents for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/documents")

    def get_document(self, contact_id: int, document_id: int) -> dict:
        """Get a specific document."""
        return self._request("GET", f"/contacts/{contact_id}/documents/{document_id}")

    def upload_document(self, contact_id: int, doc_data: dict) -> dict:
        """Upload/create a document on a contact."""
        return self._request("POST", f"/contacts/{contact_id}/documents", body=doc_data)

    def update_document(self, contact_id: int, document_id: int, doc_data: dict) -> dict:
        """Update a document."""
        return self._request("PUT", f"/contacts/{contact_id}/documents/{document_id}", body=doc_data)

    def delete_document(self, contact_id: int, document_id: int) -> dict:
        """Delete a document from a contact."""
        return self._request("DELETE", f"/contacts/{contact_id}/documents/{document_id}")

    def generate_document(self, doc_data: dict) -> dict:
        """Generate a document from a template."""
        return self._request("POST", "/documents/generate", body=doc_data)

    def generate_document_package(self, package_data: dict) -> dict:
        """Generate a document package."""
        return self._request("POST", "/documents/packages/generate", body=package_data)

    # ══════════════════════════════════════════════════════════
    #  TASKS
    # ══════════════════════════════════════════════════════════

    def create_task(self, task_data: dict) -> dict:
        """Create a task."""
        return self._request("POST", "/tasks", body=task_data)

    def get_task(self, task_id: int) -> dict:
        """Get a task by ID."""
        return self._request("GET", f"/tasks/{task_id}")

    def update_task(self, task_id: int, task_data: dict) -> dict:
        """Update a task."""
        return self._request("PUT", f"/tasks/{task_id}", body=task_data)

    def delete_task(self, task_id: int) -> dict:
        """Delete a task."""
        return self._request("DELETE", f"/tasks/{task_id}")

    def complete_task(self, task_id: int) -> dict:
        """Mark a task as complete."""
        return self._request("POST", f"/tasks/{task_id}/complete")

    # ══════════════════════════════════════════════════════════
    #  CALENDAR EVENTS
    # ══════════════════════════════════════════════════════════

    def create_event(self, event_data: dict) -> dict:
        """Create a calendar event."""
        return self._request("POST", "/events", body=event_data)

    def get_event(self, event_id: int) -> dict:
        """Get an event by ID."""
        return self._request("GET", f"/events/{event_id}")

    def update_event(self, event_id: int, event_data: dict) -> dict:
        """Update a calendar event."""
        return self._request("PUT", f"/events/{event_id}", body=event_data)

    def delete_event(self, event_id: int) -> dict:
        """Delete a calendar event."""
        return self._request("DELETE", f"/events/{event_id}")

    # ══════════════════════════════════════════════════════════
    #  CALLS
    # ══════════════════════════════════════════════════════════

    def create_call(self, contact_id: int, call_data: dict) -> dict:
        """Create a call record."""
        return self._request("POST", f"/contacts/{contact_id}/calls", body=call_data)

    def get_call(self, call_id: int) -> dict:
        """Get a call record."""
        return self._request("GET", f"/calls/{call_id}")

    def update_call(self, call_id: int, call_data: dict) -> dict:
        """Update a call record."""
        return self._request("PUT", f"/calls/{call_id}", body=call_data)

    def delete_call(self, call_id: int) -> dict:
        """Delete a call record."""
        return self._request("DELETE", f"/calls/{call_id}")

    def get_call_dispositions(self) -> dict:
        """Get all call disposition options."""
        return self._request("GET", "/calls/dispositions")

    # ══════════════════════════════════════════════════════════
    #  WORKFLOW
    # ══════════════════════════════════════════════════════════

    def get_workflow_history(self, contact_id: int) -> dict:
        """Get status and workflow history for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/workflow")

    def list_stages_statuses(self) -> dict:
        """List all available stages and statuses."""
        return self._request("GET", "/workflow/stages")

    def update_contact_status(self, contact_id: int, status_data: dict) -> dict:
        """Update a contact's workflow status."""
        return self._request("PUT", f"/contacts/{contact_id}/workflow", body=status_data)

    # ══════════════════════════════════════════════════════════
    #  BANKING
    # ══════════════════════════════════════════════════════════

    def get_bank_details(self, contact_id: int) -> dict:
        """Get bank account details for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/banking")

    def get_bank_account(self, contact_id: int, bank_id: int) -> dict:
        """Get a specific bank account."""
        return self._request("GET", f"/contacts/{contact_id}/banking/{bank_id}")

    def create_bank_account(self, contact_id: int, bank_data: dict) -> dict:
        """Create a bank account for a contact."""
        return self._request("POST", f"/contacts/{contact_id}/banking", body=bank_data)

    def update_bank_account(self, contact_id: int, bank_id: int, bank_data: dict) -> dict:
        """Update a bank account."""
        return self._request("PUT", f"/contacts/{contact_id}/banking/{bank_id}", body=bank_data)

    # ══════════════════════════════════════════════════════════
    #  CREDIT REPORTS
    # ══════════════════════════════════════════════════════════

    def get_last_credit_report(self, contact_id: int) -> dict:
        """Get the last credit report for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/credit-reports/last")

    def pull_credit(self, contact_id: int, credit_data: dict) -> dict:
        """Pull a credit report for a contact."""
        return self._request("POST", f"/contacts/{contact_id}/credit-reports/pull", body=credit_data)

    # ══════════════════════════════════════════════════════════
    #  SETTLEMENT OFFERS
    # ══════════════════════════════════════════════════════════

    def create_settlement_offer(self, offer_data: dict) -> dict:
        """Create a settlement offer."""
        return self._request("POST", "/settlement-offers", body=offer_data)

    def get_settlement_offer(self, offer_id: int) -> dict:
        """Get a settlement offer."""
        return self._request("GET", f"/settlement-offers/{offer_id}")

    def update_settlement_offer(self, offer_id: int, offer_data: dict) -> dict:
        """Update a settlement offer."""
        return self._request("PUT", f"/settlement-offers/{offer_id}", body=offer_data)

    def delete_settlement_offer(self, offer_id: int) -> dict:
        """Delete a settlement offer."""
        return self._request("DELETE", f"/settlement-offers/{offer_id}")

    def update_settlement_offer_status(self, offer_id: int, status_data: dict) -> dict:
        """Update status of a settlement offer."""
        return self._request("PUT", f"/settlement-offers/{offer_id}/status", body=status_data)

    def void_settlement_offer(self, offer_id: int) -> dict:
        """Void a settlement offer."""
        return self._request("POST", f"/settlement-offers/{offer_id}/void")

    def get_settlement_offers_on_debt(self, debt_id: int) -> dict:
        """Get all settlement offers on a debt."""
        return self._request("GET", f"/debts/{debt_id}/settlement-offers")

    def get_all_offer_statuses(self) -> dict:
        """Get all settlement offer statuses."""
        return self._request("GET", "/settlement-offers/statuses")

    def get_offer_status_workflow(self) -> dict:
        """Get the settlement offer status workflow."""
        return self._request("GET", "/settlement-offers/workflow")

    # ══════════════════════════════════════════════════════════
    #  ENROLLMENT
    # ══════════════════════════════════════════════════════════

    def create_enrollment_plans(self, contact_id: int, plan_data: dict) -> dict:
        """Create enrollment plans for a contact."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/plans", body=plan_data)

    def update_enrollment_plans(self, contact_id: int, plan_data: dict) -> dict:
        """Update enrollment plans."""
        return self._request("PUT", f"/contacts/{contact_id}/enrollment/plans", body=plan_data)

    def delete_enrollment_plans(self, contact_id: int) -> dict:
        """Delete enrollment plans."""
        return self._request("DELETE", f"/contacts/{contact_id}/enrollment/plans")

    def get_enrollment_plans(self, contact_id: int) -> dict:
        """Get enrollment plans for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/enrollment/plans")

    def submit_for_enrollment(self, contact_id: int, data: dict = None) -> dict:
        """Submit a contact for enrollment."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/submit", body=data or {})

    def approve_enrollment(self, contact_id: int) -> dict:
        """Approve a contact for enrollment."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/approve")

    def enroll_contact(self, contact_id: int) -> dict:
        """Enroll a contact."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/enroll")

    def get_enrollment_details(self, contact_id: int) -> dict:
        """Get enrollment details."""
        return self._request("GET", f"/contacts/{contact_id}/enrollment")

    def pause_contact(self, contact_id: int) -> dict:
        """Pause a contact's enrollment."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/pause")

    def resume_payments(self, contact_id: int) -> dict:
        """Resume payments for a contact."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/resume")

    def return_contact(self, contact_id: int) -> dict:
        """Return a contact's enrollment."""
        return self._request("POST", f"/contacts/{contact_id}/enrollment/return")

    def get_gateway_balance(self, contact_id: int) -> dict:
        """Get gateway balance for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/enrollment/gateway-balance")

    # ══════════════════════════════════════════════════════════
    #  TRANSACTIONS
    # ══════════════════════════════════════════════════════════

    def get_contact_transactions(self, contact_id: int) -> dict:
        """Get all transactions for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/transactions")

    def get_transaction_types(self) -> dict:
        """Get all transaction types."""
        return self._request("GET", "/transactions/types")

    def get_transaction_subtypes(self) -> dict:
        """Get all transaction subtypes."""
        return self._request("GET", "/transactions/subtypes")

    # ══════════════════════════════════════════════════════════
    #  USERS
    # ══════════════════════════════════════════════════════════

    def get_current_user(self) -> dict:
        """Get the current authenticated user."""
        return self._request("GET", "/users/me")

    def get_all_users(self) -> dict:
        """Get all users."""
        return self._request("GET", "/users")

    def get_user(self, user_id: int) -> dict:
        """Get a user by ID."""
        return self._request("GET", f"/users/{user_id}")

    def create_user(self, user_data: dict) -> dict:
        """Create a new user."""
        return self._request("POST", "/users", body=user_data)

    def update_user(self, user_id: int, user_data: dict) -> dict:
        """Update a user."""
        return self._request("PUT", f"/users/{user_id}", body=user_data)

    def delete_user(self, user_id: int) -> dict:
        """Delete a user."""
        return self._request("DELETE", f"/users/{user_id}")

    def get_user_tasks(self, user_id: int) -> dict:
        """Get tasks assigned to a user."""
        return self._request("GET", f"/users/{user_id}/tasks")

    def get_user_events(self, user_id: int) -> dict:
        """Get events for a user."""
        return self._request("GET", f"/users/{user_id}/events")

    # ══════════════════════════════════════════════════════════
    #  TEAMS
    # ══════════════════════════════════════════════════════════

    def get_all_teams(self) -> dict:
        """Get all teams."""
        return self._request("GET", "/teams")

    def get_team(self, team_id: int) -> dict:
        """Get a team by ID."""
        return self._request("GET", f"/teams/{team_id}")

    def create_team(self, team_data: dict) -> dict:
        """Create a team."""
        return self._request("POST", "/teams", body=team_data)

    def update_team(self, team_id: int, team_data: dict) -> dict:
        """Update a team."""
        return self._request("PUT", f"/teams/{team_id}", body=team_data)

    def delete_team(self, team_id: int) -> dict:
        """Delete a team."""
        return self._request("DELETE", f"/teams/{team_id}")

    # ══════════════════════════════════════════════════════════
    #  CAMPAIGNS (Marketing)
    # ══════════════════════════════════════════════════════════

    def get_all_campaigns(self) -> dict:
        """Get all campaigns."""
        return self._request("GET", "/campaigns")

    def get_campaign(self, campaign_id: int) -> dict:
        """Get a campaign by ID."""
        return self._request("GET", f"/campaigns/{campaign_id}")

    def create_campaign(self, campaign_data: dict) -> dict:
        """Create a campaign."""
        return self._request("POST", "/campaigns", body=campaign_data)

    def update_campaign(self, campaign_id: int, campaign_data: dict) -> dict:
        """Update a campaign."""
        return self._request("PUT", f"/campaigns/{campaign_id}", body=campaign_data)

    def delete_campaign(self, campaign_id: int) -> dict:
        """Delete a campaign."""
        return self._request("DELETE", f"/campaigns/{campaign_id}")

    def get_email_templates(self) -> dict:
        """Get all email templates."""
        return self._request("GET", "/email-templates")

    # ══════════════════════════════════════════════════════════
    #  ADMIN / PLATFORM
    # ══════════════════════════════════════════════════════════

    def get_all_debt_types(self) -> dict:
        """Get all debt types."""
        return self._request("GET", "/admin/debt-types")

    def get_all_debt_statuses(self) -> dict:
        """Get all debt statuses."""
        return self._request("GET", "/admin/debt-statuses")

    def get_contact_note_types(self) -> dict:
        """Get all contact note types."""
        return self._request("GET", "/admin/note-types")

    def get_document_templates(self) -> dict:
        """List all document templates."""
        return self._request("GET", "/documents/templates")

    def get_document_packages(self) -> dict:
        """List all document packages."""
        return self._request("GET", "/documents/packages")

    def get_document_types(self) -> dict:
        """Get all document types."""
        return self._request("GET", "/documents/types")

    def get_payees(self) -> dict:
        """Get all payees."""
        return self._request("GET", "/admin/payees")

    def get_data_sources(self) -> dict:
        """Get all data sources."""
        return self._request("GET", "/data-sources")

    # ══════════════════════════════════════════════════════════
    #  SERVICING — Creditors & Statements
    # ══════════════════════════════════════════════════════════

    def get_creditor(self, creditor_id: int) -> dict:
        """Get a creditor."""
        return self._request("GET", f"/creditors/{creditor_id}")

    def create_creditor(self, creditor_data: dict) -> dict:
        """Create a creditor."""
        return self._request("POST", "/creditors", body=creditor_data)

    def calculate_quote(self, contact_id: int, quote_data: dict) -> dict:
        """Calculate a settlement quote for a contact."""
        return self._request("POST", f"/contacts/{contact_id}/statements/quote", body=quote_data)

    def get_monthly_statement(self, contact_id: int) -> dict:
        """Get monthly statement for a contact."""
        return self._request("GET", f"/contacts/{contact_id}/statements/monthly")

    # ══════════════════════════════════════════════════════════
    #  UTILITIES
    # ══════════════════════════════════════════════════════════

    def search_by_phone(self, phone: str) -> dict:
        """Search contacts by phone number."""
        return self._request("GET", "/utilities/search-by-phone", params={"phone": phone})

    def validate_routing_number(self, routing_number: str) -> dict:
        """Validate a bank routing number."""
        return self._request("GET", "/utilities/routing-validation", params={"routingNumber": routing_number})

    # ══════════════════════════════════════════════════════════
    #  BULK OPERATIONS
    # ══════════════════════════════════════════════════════════

    def bulk_update_contacts(self, contacts_data: list) -> dict:
        """Bulk update multiple contacts."""
        return self._request("PUT", "/contacts/bulk", body={"contacts": contacts_data})

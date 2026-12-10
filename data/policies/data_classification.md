# Data Classification Policy

## 1. Purpose and Scope

This policy defines how Northwind Systems classifies its data so that each type of data is protected appropriately. It applies to all employees, contractors, and third-party vendors who create, access, store, or transmit company data.

## 2. Public Data

Public data is information approved for release outside the company, such as published marketing material, press releases, and public product documentation. Public data has no access restrictions and may be shared with any vendor without a Data Processing Agreement (DPA).

## 3. Confidential Data

Confidential data is non-public business information whose disclosure could harm the company. Examples include contracts, financial reports, source code, and production system logs. Confidential data may only be shared with parties who have a legitimate business need and are bound by confidentiality obligations.

## 4. Personally Identifiable Information (PII)

PII is any information that can identify an individual, including names, email addresses, phone numbers, home addresses, national ID numbers, and payment details. All customer records are treated as PII. PII is the most sensitive classification and carries the strictest handling requirements. The customer database (customer-db) and any export of it contain PII.

## 5. Handling Requirements

PII must be encrypted in transit and at rest. PII must never be copied to personal devices or unapproved tools. Production logs (prod-logs) are classified as Confidential because they may incidentally contain PII, and must be handled as Confidential data at minimum. Any suspected exposure of PII must be reported to the Security team within 24 hours.

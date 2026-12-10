# Access Control Standard

## 1. Purpose and Scope

This standard defines who may access company systems and at what level. It applies to every access grant given to an employee or contractor.

## 2. Least Privilege

Every person receives the minimum access needed to perform their role. Access levels are read, write, and admin. Admin access is granted only when write access is not sufficient.

## 3. Employee Access

Employees may be granted access to systems required by their role, subject to manager approval. Employees may hold read or write access to production systems with manager approval. Only employees may hold admin access on any system.

## 4. Contractor Access

Contractors must not be granted access to production logs (prod-logs) or to the customer database (customer-db), because these systems contain Confidential data and PII. Contractors may be granted read-only access to non-production systems such as staging-app and the internal wiki. Contractors must never receive write or admin access on any system. Every contractor grant must have an expiry date.

## 5. Production Systems

Production systems include prod-logs and customer-db. Access to production systems requires written manager approval and must be logged. Admin access to production systems is limited to employees on the platform team.

## 6. Access Review and Expiry

All grants must have an expiry date. A grant that has passed its expiry date is considered expired and must be revoked within 7 days. Managers review all active grants for their team every quarter.

## 7. Exceptions

Any deviation from this standard requires a written exception approved by the Chief Information Security Officer (CISO). An exception must state the business justification, the approved scope, and an end date.

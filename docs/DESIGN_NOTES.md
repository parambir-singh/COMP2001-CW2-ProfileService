# CW1 to CW2 design evolution

CW1's `Member`, `Location`, `ActivityType`, `MemberActivity` and `MemberLog` structure
is retained as the starting point. CW2 moves the implementation into schema `CW2` as
required by the brief and adds timestamps, stronger role/email constraints, update
timestamp maintenance, insert/delete audit events and procedures used by the API.

`MemberActivity(MemberID, ActivityTypeID)` is a linked entity resolving the many-to-many
relationship between Member and ActivityType. Both columns are foreign keys and together
form one composite primary key. In a field grid they should be marked `PK (composite)` and
`FK`, not independently `PK, FK`.

The CW1 partial ERD's use of Username as a key in MemberActivity should not be carried
forward because the implemented CW1 schema uses `MemberID` as the parent key. The logical
CW2 ERD must match the deployed SQL, not the earlier partial ERD.

The 3NF notation in the CW1 report should be corrected using the lecturer's taught
normalisation method. The feedback confirms the notation is wrong but does not provide
the lecture-specific notation. Obtain the relevant lecture slides/notes before finalising
the normalisation appendix; do not invent a module convention.

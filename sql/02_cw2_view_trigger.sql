/* Multi-row-safe audit triggers and the profile view. */
CREATE OR ALTER TRIGGER CW2.trg_Member_AuditInsert
ON CW2.Member
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO CW2.MemberLog (MemberID, Username, Email, EventType)
    SELECT MemberID, Username, Email, N'INSERT'
    FROM inserted;
END;
GO

CREATE OR ALTER TRIGGER CW2.trg_Member_AuditDelete
ON CW2.Member
AFTER DELETE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO CW2.MemberLog (MemberID, Username, Email, EventType)
    SELECT MemberID, Username, Email, N'DELETE'
    FROM deleted;
END;
GO

CREATE OR ALTER VIEW CW2.vw_MemberProfile
AS
SELECT
    m.MemberID, m.Username, m.Email, l.City, l.Country, m.AccountRole,
    ma.ActivityTypeID, at.ActivityName, m.CreatedAt, m.UpdatedAt
FROM CW2.Member AS m
LEFT JOIN CW2.Location AS l ON l.LocationID = m.LocationID
LEFT JOIN CW2.MemberActivity AS ma ON ma.MemberID = m.MemberID
LEFT JOIN CW2.ActivityType AS at ON at.ActivityTypeID = ma.ActivityTypeID;
GO

/*
Run only after 01-03. Sample profiles correspond to the three Authenticator
accounts in the coursework brief. Passwords are NOT stored in this database.
Confirm the authenticator response contract before testing /auth/login.
*/
IF NOT EXISTS (SELECT 1 FROM CW2.ActivityType)
BEGIN
    INSERT INTO CW2.ActivityType (ActivityName)
    VALUES (N'Hiking'), (N'Walking'), (N'Running'), (N'Cycling');
END;
GO

IF NOT EXISTS (SELECT 1 FROM CW2.Member WHERE Email = N'grace@plymouth.ac.uk')
BEGIN
    DECLARE @Plymouth INT;
    EXEC CW2.usp_Location_GetOrCreate @City=N'Plymouth', @Country=N'UK';
    SELECT @Plymouth=LocationID FROM CW2.Location WHERE City=N'Plymouth';
    EXEC CW2.usp_Member_Create N'Grace Hopper', N'grace@plymouth.ac.uk', @Plymouth, N'Member';
END;
GO
IF NOT EXISTS (SELECT 1 FROM CW2.Member WHERE Email = N'tim@plymouth.ac.uk')
BEGIN
    DECLARE @London INT;
    EXEC CW2.usp_Location_GetOrCreate @City=N'London', @Country=N'UK';
    SELECT @London=LocationID FROM CW2.Location WHERE City=N'London';
    EXEC CW2.usp_Member_Create N'Tim Berners-Lee', N'tim@plymouth.ac.uk', @London, N'Member';
END;
GO
IF NOT EXISTS (SELECT 1 FROM CW2.Member WHERE Email = N'ada@plymouth.ac.uk')
BEGIN
    DECLARE @Bristol INT;
    EXEC CW2.usp_Location_GetOrCreate @City=N'Bristol', @Country=N'UK';
    SELECT @Bristol=LocationID FROM CW2.Location WHERE City=N'Bristol';
    EXEC CW2.usp_Member_Create N'Ada Lovelace', N'ada@plymouth.ac.uk', @Bristol, N'Admin';
END;
GO

DECLARE @Hiking INT=(SELECT ActivityTypeID FROM CW2.ActivityType WHERE ActivityName=N'Hiking');
DECLARE @Walking INT=(SELECT ActivityTypeID FROM CW2.ActivityType WHERE ActivityName=N'Walking');
DECLARE @Running INT=(SELECT ActivityTypeID FROM CW2.ActivityType WHERE ActivityName=N'Running');
DECLARE @Cycling INT=(SELECT ActivityTypeID FROM CW2.ActivityType WHERE ActivityName=N'Cycling');
DECLARE @Grace INT=(SELECT MemberID FROM CW2.Member WHERE Email=N'grace@plymouth.ac.uk');
DECLARE @Tim INT=(SELECT MemberID FROM CW2.Member WHERE Email=N'tim@plymouth.ac.uk');
DECLARE @Ada INT=(SELECT MemberID FROM CW2.Member WHERE Email=N'ada@plymouth.ac.uk');

IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Grace AND ActivityTypeID=@Hiking)
    EXEC CW2.usp_MemberActivity_Add @Grace, @Hiking;
IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Grace AND ActivityTypeID=@Walking)
    EXEC CW2.usp_MemberActivity_Add @Grace, @Walking;
IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Tim AND ActivityTypeID=@Walking)
    EXEC CW2.usp_MemberActivity_Add @Tim, @Walking;
IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Tim AND ActivityTypeID=@Cycling)
    EXEC CW2.usp_MemberActivity_Add @Tim, @Cycling;
IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Ada AND ActivityTypeID=@Hiking)
    EXEC CW2.usp_MemberActivity_Add @Ada, @Hiking;
IF NOT EXISTS (SELECT 1 FROM CW2.MemberActivity WHERE MemberID=@Ada AND ActivityTypeID=@Running)
    EXEC CW2.usp_MemberActivity_Add @Ada, @Running;
GO

/* Smoke-test evidence queries: capture result grids in SQL Server tooling. */
SELECT * FROM CW2.Location;
SELECT * FROM CW2.ActivityType;
SELECT * FROM CW2.Member;
SELECT * FROM CW2.MemberActivity;
SELECT * FROM CW2.MemberLog;
SELECT * FROM CW2.vw_MemberProfile;
GO

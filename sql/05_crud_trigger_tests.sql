/*
CW2 CRUD and trigger evidence. Run after 01-04 on the CW2 schema.
Each step is its own batch (separated by GO). Screenshot each result grid for the report.
Step 0 removes 'Test Member' from earlier runs, so the script can be run more than once.
*/

-- Step 0: clean up from any previous run (the trigger logs a DELETE)
DELETE FROM CW2.Member WHERE Username = N'Test Member';
GO

-- Step 1 (before): the profiles that exist before the test
EXEC CW2.usp_MemberProfile_Read;
GO

-- Step 2: create. The INSERT trigger logs it.
EXEC CW2.usp_Location_GetOrCreate @City = N'Plymouth', @Country = N'UK';
DECLARE @PlymouthID INT = (SELECT LocationID FROM CW2.Location WHERE City = N'Plymouth');
EXEC CW2.usp_Member_Create @Username = N'Test Member', @Email = N'test.member@plymouth.ac.uk',
     @LocationID = @PlymouthID, @AccountRole = N'Member';
GO

-- Step 3 (after create): the new profile
DECLARE @TestID INT = (SELECT MemberID FROM CW2.Member WHERE Username = N'Test Member');
EXEC CW2.usp_MemberProfile_Read @MemberID = @TestID;
GO

-- Step 4: update the location to London
EXEC CW2.usp_Location_GetOrCreate @City = N'London', @Country = N'UK';
DECLARE @TestID INT = (SELECT MemberID FROM CW2.Member WHERE Username = N'Test Member');
DECLARE @LondonID INT = (SELECT LocationID FROM CW2.Location WHERE City = N'London');
EXEC CW2.usp_Member_Update @MemberID = @TestID, @Username = N'Test Member',
     @Email = N'test.member@plymouth.ac.uk', @LocationID = @LondonID, @AccountRole = N'Member';
GO

-- Step 5 (after update)
DECLARE @TestID INT = (SELECT MemberID FROM CW2.Member WHERE Username = N'Test Member');
EXEC CW2.usp_MemberProfile_Read @MemberID = @TestID;
GO

-- Step 6: add and then remove a preferred activity (linked table)
DECLARE @TestID INT = (SELECT MemberID FROM CW2.Member WHERE Username = N'Test Member');
DECLARE @HikingID INT = (SELECT ActivityTypeID FROM CW2.ActivityType WHERE ActivityName = N'Hiking');
EXEC CW2.usp_MemberActivity_Add @MemberID = @TestID, @ActivityTypeID = @HikingID;
EXEC CW2.usp_MemberProfile_Read @MemberID = @TestID;
EXEC CW2.usp_MemberActivity_Remove @MemberID = @TestID, @ActivityTypeID = @HikingID;
EXEC CW2.usp_MemberProfile_Read @MemberID = @TestID;
GO

-- Step 7: delete, then read the same ID (the DELETE trigger logs it; the read returns 0 rows)
DECLARE @TestID INT = (SELECT MemberID FROM CW2.Member WHERE Username = N'Test Member');
EXEC CW2.usp_Member_Delete @MemberID = @TestID;
EXEC CW2.usp_MemberProfile_Read @MemberID = @TestID;
GO

-- Step 8 (after delete): no test rows left, and the log keeps the INSERT and DELETE events
SELECT COUNT(*) AS TestMembersLeft FROM CW2.Member WHERE Username = N'Test Member';
SELECT * FROM CW2.MemberLog ORDER BY LogID;
GO

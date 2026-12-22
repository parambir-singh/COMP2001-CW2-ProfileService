/* Stored procedure interface consumed by app/db.py and app/services.py. */
CREATE OR ALTER PROCEDURE CW2.usp_Location_GetOrCreate
    @City NVARCHAR(60), @Country NVARCHAR(60)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @LocationID INT;
    SELECT @LocationID = LocationID FROM CW2.Location WHERE City = @City;
    IF @LocationID IS NULL
    BEGIN
        INSERT INTO CW2.Location (City, Country) VALUES (@City, @Country);
        SET @LocationID = CONVERT(INT, SCOPE_IDENTITY());
    END
    ELSE IF EXISTS (SELECT 1 FROM CW2.Location WHERE LocationID = @LocationID AND Country <> @Country)
        THROW 50001, 'The city already exists with a different country.', 1;
    SELECT @LocationID AS LocationID;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_Location_Read
AS
BEGIN
    SET NOCOUNT ON;
    SELECT LocationID, City, Country FROM CW2.Location ORDER BY City;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_ActivityType_Read
AS
BEGIN
    SET NOCOUNT ON;
    SELECT ActivityTypeID, ActivityName FROM CW2.ActivityType ORDER BY ActivityName;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_Member_GetByEmail
    @Email NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SELECT MemberID, Username, Email, AccountRole
    FROM CW2.Member WHERE Email = @Email;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_MemberProfile_Read
    @MemberID INT = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SELECT MemberID, Username, Email, City, Country, AccountRole,
           ActivityTypeID, ActivityName, CreatedAt, UpdatedAt
    FROM CW2.vw_MemberProfile
    WHERE @MemberID IS NULL OR MemberID = @MemberID
    ORDER BY MemberID, ActivityName;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_Member_Create
    @Username NVARCHAR(50), @Email NVARCHAR(100),
    @LocationID INT = NULL, @AccountRole NVARCHAR(20) = N'Member'
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO CW2.Member (Username, Email, LocationID, AccountRole)
    VALUES (@Username, @Email, @LocationID, @AccountRole);
    SELECT CONVERT(INT, SCOPE_IDENTITY()) AS NewMemberID;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_Member_Update
    @MemberID INT, @Username NVARCHAR(50), @Email NVARCHAR(100),
    @LocationID INT = NULL, @AccountRole NVARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE CW2.Member
    SET Username = @Username, Email = @Email, LocationID = @LocationID,
        AccountRole = @AccountRole, UpdatedAt = SYSUTCDATETIME()
    WHERE MemberID = @MemberID;
    SELECT @@ROWCOUNT AS RowsAffected;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_Member_Delete
    @MemberID INT
AS
BEGIN
    SET NOCOUNT ON;
    DELETE FROM CW2.Member WHERE MemberID = @MemberID;
    SELECT @@ROWCOUNT AS RowsAffected;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_MemberActivity_Add
    @MemberID INT, @ActivityTypeID INT
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO CW2.MemberActivity (MemberID, ActivityTypeID)
    VALUES (@MemberID, @ActivityTypeID);
    SELECT CAST(1 AS INT) AS RowsAffected;
END;
GO

CREATE OR ALTER PROCEDURE CW2.usp_MemberActivity_Remove
    @MemberID INT, @ActivityTypeID INT
AS
BEGIN
    SET NOCOUNT ON;
    DELETE FROM CW2.MemberActivity
    WHERE MemberID = @MemberID AND ActivityTypeID = @ActivityTypeID;
    SELECT @@ROWCOUNT AS RowsAffected;
END;
GO

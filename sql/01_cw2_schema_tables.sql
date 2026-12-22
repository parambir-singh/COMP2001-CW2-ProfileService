/*
COMP2001 CW2 - ProfileService database.
Run against your allocated Microsoft SQL Server database.
Fresh-install script: do not run over an existing CW2 schema without a backup.
*/
IF SCHEMA_ID(N'CW2') IS NULL EXEC(N'CREATE SCHEMA CW2');
GO

CREATE TABLE CW2.Location (
    LocationID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_CW2_Location PRIMARY KEY,
    City NVARCHAR(60) NOT NULL,
    Country NVARCHAR(60) NOT NULL,
    CONSTRAINT UQ_CW2_Location_City UNIQUE (City),
    CONSTRAINT CK_CW2_Location_City CHECK (LEN(LTRIM(RTRIM(City))) > 0),
    CONSTRAINT CK_CW2_Location_Country CHECK (LEN(LTRIM(RTRIM(Country))) > 0)
);
GO

CREATE TABLE CW2.ActivityType (
    ActivityTypeID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_CW2_ActivityType PRIMARY KEY,
    ActivityName NVARCHAR(50) NOT NULL,
    CONSTRAINT UQ_CW2_ActivityType_Name UNIQUE (ActivityName)
);
GO

CREATE TABLE CW2.Member (
    MemberID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_CW2_Member PRIMARY KEY,
    Username NVARCHAR(50) NOT NULL,
    Email NVARCHAR(100) NOT NULL,
    LocationID INT NULL,
    AccountRole NVARCHAR(20) NOT NULL CONSTRAINT DF_CW2_Member_Role DEFAULT N'Member',
    CreatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_CW2_Member_Created DEFAULT SYSUTCDATETIME(),
    UpdatedAt DATETIME2(0) NOT NULL CONSTRAINT DF_CW2_Member_Updated DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_CW2_Member_Username UNIQUE (Username),
    CONSTRAINT UQ_CW2_Member_Email UNIQUE (Email),
    CONSTRAINT CK_CW2_Member_Email CHECK (Email LIKE N'%_@_%._%'),
    CONSTRAINT CK_CW2_Member_Role CHECK (AccountRole IN (N'Member', N'Admin')),
    CONSTRAINT FK_CW2_Member_Location FOREIGN KEY (LocationID)
        REFERENCES CW2.Location(LocationID) ON DELETE SET NULL
);
GO

/* Correct composite-key notation: both columns are FK and together form the PK.
   Neither FK retains PK status from its parent table. */
CREATE TABLE CW2.MemberActivity (
    MemberID INT NOT NULL,
    ActivityTypeID INT NOT NULL,
    CONSTRAINT PK_CW2_MemberActivity PRIMARY KEY (MemberID, ActivityTypeID),
    CONSTRAINT FK_CW2_MemberActivity_Member FOREIGN KEY (MemberID)
        REFERENCES CW2.Member(MemberID) ON DELETE CASCADE,
    CONSTRAINT FK_CW2_MemberActivity_ActivityType FOREIGN KEY (ActivityTypeID)
        REFERENCES CW2.ActivityType(ActivityTypeID)
);
GO

CREATE TABLE CW2.MemberLog (
    LogID BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_CW2_MemberLog PRIMARY KEY,
    MemberID INT NOT NULL,
    Username NVARCHAR(50) NOT NULL,
    Email NVARCHAR(100) NOT NULL,
    EventType NVARCHAR(20) NOT NULL CONSTRAINT DF_CW2_MemberLog_Event DEFAULT N'INSERT',
    LoggedAt DATETIME2(0) NOT NULL CONSTRAINT DF_CW2_MemberLog_Logged DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_CW2_MemberLog_Event CHECK (EventType IN (N'INSERT', N'DELETE'))
);
GO

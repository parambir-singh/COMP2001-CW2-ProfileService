# Product backlog-to-endpoint mapping (provisional)

The Figure 2 image in the supplied .docx is a 1x1-pixel placeholder, so the backlog graphic could not be read. The following
mapping is grounded in the brief's textual requirement for CRUD endpoints and the
ProfileService scope; it must be checked against the original backlog graphic.

| Functional requirement | API endpoint | Database object |
|---|---|---|
| Authenticate an existing account | POST `/api/v1/auth/login` | Authenticator API + `usp_Member_GetByEmail` |
| Register a new user (username only) | POST `/api/v1/auth/register` | Authenticator API + `usp_Member_GetByEmail`, `usp_Member_Create`, insert trigger |
| Admin creates a profile | POST `/api/v1/members` | `usp_Member_Create`, insert trigger |
| Read all profiles (admin) | GET `/api/v1/members` | `vw_MemberProfile`, `usp_MemberProfile_Read` |
| Read a profile | GET `/api/v1/members/{id}` | `usp_MemberProfile_Read` |
| Update a profile | PUT `/api/v1/members/{id}` | `usp_Member_Update` |
| Delete a profile | DELETE `/api/v1/members/{id}` | `usp_Member_Delete`, cascade, delete audit trigger |
| Read preferred activities | GET `/api/v1/members/{id}/activities` | profile view |
| Add/remove preferred activity | POST/DELETE `/api/v1/members/{id}/activities...` | MemberActivity procedures |
| Read lookup lists | GET `/api/v1/lookups/activity-types`, `/locations` | lookup procedures |

## Actor/use-case interpretation

- **Member:** login, view own profile, update own profile, delete own profile, view/add/remove own preferred activities.
- **Admin:** all Member actions plus list/create/manage any member profile.
- **Authenticator API:** external credential-verification actor; it does not store Trail App roles.

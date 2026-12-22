"""REST API and Swagger/OpenAPI interface."""
from flask import Blueprint, current_app, g, request
from flask_restx import Api, Resource, fields
from . import auth, db, services, validation
from .errors import ApiError
from .extensions import limiter

blueprint = Blueprint("api", __name__, url_prefix="/api/v1")
api = Api(
    blueprint, title="Country Trust Trail App - ProfileService",
    version="1.0", doc="/docs",
    description="ProfileService API. Login, then Authorize using 'Bearer <token>'.",
    authorizations={"Bearer": {"type": "apiKey", "in": "header", "name": "Authorization"}},
    security="Bearer",
)
auth_ns = api.namespace("auth", description="Authenticator login")
members_ns = api.namespace("members", description="Member profiles")
lookups_ns = api.namespace("lookups", description="Reference data")

login_model = auth_ns.model("Login", {
    "email": fields.String(required=True, example="grace@plymouth.ac.uk"),
    "password": fields.String(required=True),
})
register_model = auth_ns.model("Register", {
    "email": fields.String(required=True, example="grace@plymouth.ac.uk"),
    "password": fields.String(required=True),
    "username": fields.String(required=True, example="Grace Hopper"),
})
member_update_model = members_ns.model("MemberUpdate", {
    "username": fields.String, "email": fields.String,
    "city": fields.String, "country": fields.String,
})
member_model = members_ns.model("MemberInput", {
    "username": fields.String(required=True),
    "email": fields.String(required=True),
    "city": fields.String,
    "country": fields.String,
    "accountRole": fields.String(enum=["Member", "Admin"]),
})
activity_model = members_ns.model("ActivityInput", {
    "activityTypeId": fields.Integer(required=True),
})
activity_out = members_ns.model("Activity", {
    "activityTypeId": fields.Integer, "name": fields.String,
})
profile_out = members_ns.model("Profile", {
    "memberId": fields.Integer, "username": fields.String, "email": fields.String,
    "city": fields.String, "country": fields.String, "accountRole": fields.String,
    "activities": fields.List(fields.Nested(activity_out)),
})

@api.errorhandler(ApiError)
def api_error(error):
    body = {"message": error.message}
    if error.errors:
        body["errors"] = error.errors
    return body, error.status

@api.errorhandler(db.IntegrityError)
def integrity_error(_error):
    return {"message": "The request conflicts with existing data (for example, a duplicate username or email)."}, 409

@api.errorhandler(db.ConflictError)
def conflict_error(_error):
    return {"message": "That city is already recorded with a different country. Use the existing country or a different city name."}, 409

@api.errorhandler(db.DatabaseUnavailable)
def database_error(_error):
    return {"message": "The database is currently unavailable."}, 503

def json_body():
    body = request.get_json(silent=True)
    if body is None:
        raise ApiError(400, "Provide a valid JSON request body.")
    return body

@auth_ns.route("/login")
class Login(Resource):
    decorators = [limiter.limit(lambda: current_app.config["LOGIN_RATE_LIMIT"])]
    @auth_ns.doc(security=None)
    @auth_ns.expect(login_model)
    def post(self):
        """Verify credentials with the university Authenticator API."""
        email, password = validation.clean_login(json_body())
        if not auth.verify_credentials(email, password):
            raise ApiError(401, "Invalid email or password.")
        with db.transaction() as cur:
            rows = db.run_proc(cur, "usp_Member_GetByEmail", Email=email)
        if not rows:
            raise ApiError(403, "No Trail App profile exists for this account. Register first at /api/v1/auth/register.")
        member = rows[0]
        token, ttl = auth.issue_token(member["MemberID"], member["AccountRole"])
        return {"token": token, "tokenType": "Bearer", "expiresIn": ttl,
                "memberId": member["MemberID"], "username": member["Username"],
                "accountRole": member["AccountRole"]}

@auth_ns.route("/register")
class Register(Resource):
    decorators = [limiter.limit(lambda: current_app.config["LOGIN_RATE_LIMIT"])]
    @auth_ns.doc(security=None)
    @auth_ns.expect(register_model)
    def post(self):
        """New user: verify the Authenticator account, then create a profile from a username alone.
        The email comes from the verified account; the role is always Member."""
        body = json_body()
        email, password = validation.clean_login(body)
        username = validation.clean_username(body.get("username"))
        if not auth.verify_credentials(email, password):
            raise ApiError(401, "Invalid email or password.")
        with db.transaction() as cur:
            if db.run_proc(cur, "usp_Member_GetByEmail", Email=email):
                raise ApiError(409, "A Trail App profile already exists for this account.")
            new_id = services.create_member(cur, {"username": username, "email": email, "accountRole": "Member"})
            profile = services.get_profile(cur, new_id)
        token, ttl = auth.issue_token(new_id, "Member")
        return {"token": token, "tokenType": "Bearer", "expiresIn": ttl,
                "memberId": new_id, "username": profile["username"], "accountRole": "Member"}, 201

@members_ns.route("")
class MemberCollection(Resource):
    @auth.require_auth(roles=("Admin",))
    @members_ns.marshal_list_with(profile_out)
    def get(self):
        """Admin: list all member profiles."""
        with db.transaction() as cur:
            return services.list_profiles(cur)

    @auth.require_auth(roles=("Admin",))
    @members_ns.expect(member_model)
    @members_ns.marshal_with(profile_out, code=201)
    def post(self):
        """Admin: create a profile for an existing Authenticator account."""
        data = validation.clean_member(json_body())
        with db.transaction() as cur:
            new_id = services.create_member(cur, data)
            return services.get_profile(cur, new_id), 201

@members_ns.route("/<int:member_id>")
@members_ns.param("member_id", "Local member identifier")
class MemberResource(Resource):
    @auth.require_auth()
    @members_ns.marshal_with(profile_out)
    def get(self, member_id):
        """Read own profile, or any profile as Admin."""
        auth.ensure_self_or_admin(member_id)
        with db.transaction() as cur:
            return services.get_profile(cur, member_id)

    @auth.require_auth()
    @members_ns.expect(member_update_model)
    @members_ns.marshal_with(profile_out)
    def put(self, member_id):
        """Partial update: send only the fields to change. Supply null city and country to clear location."""
        auth.ensure_self_or_admin(member_id)
        data = validation.clean_member(json_body(), partial=True)
        is_admin = g.user["role"] == "Admin"
        with db.transaction() as cur:
            current = services.get_profile(cur, member_id)
            merged = {
                "username": data.get("username", current["username"]),
                "email": data.get("email", current["email"]),
                "city": data["city"] if "city" in data else current["city"],
                "country": data["country"] if "country" in data else current["country"],
            }
            if merged["email"] != current["email"] and not is_admin:
                raise ApiError(403, "Only an Admin can change an email address, because it is the login identifier.")
            new_role = data.get("accountRole") or current["accountRole"]
            if new_role != current["accountRole"] and not is_admin:
                raise ApiError(403, "Only an Admin can change account roles.")
            services.update_member(cur, member_id, merged, new_role)
            return services.get_profile(cur, member_id)

    @auth.require_auth()
    def delete(self, member_id):
        """Delete own profile, or any profile as Admin."""
        auth.ensure_self_or_admin(member_id)
        with db.transaction() as cur:
            services.delete_member(cur, member_id)
        return "", 204

@members_ns.route("/<int:member_id>/activities")
@members_ns.param("member_id", "Local member identifier")
class MemberActivityCollection(Resource):
    @auth.require_auth()
    @members_ns.marshal_list_with(activity_out)
    def get(self, member_id):
        auth.ensure_self_or_admin(member_id)
        with db.transaction() as cur:
            return services.get_profile(cur, member_id)["activities"]

    @auth.require_auth()
    @members_ns.expect(activity_model)
    @members_ns.marshal_with(profile_out, code=201)
    def post(self, member_id):
        """Add a preferred activity to a member profile."""
        auth.ensure_self_or_admin(member_id)
        activity_id = validation.clean_activity(json_body())
        with db.transaction() as cur:
            services.get_profile(cur, member_id)
            services.add_activity(cur, member_id, activity_id)
            return services.get_profile(cur, member_id), 201

@members_ns.route("/<int:member_id>/activities/<int:activity_type_id>")
@members_ns.param("member_id", "Local member identifier")
@members_ns.param("activity_type_id", "Activity type identifier")
class MemberActivityResource(Resource):
    @auth.require_auth()
    def delete(self, member_id, activity_type_id):
        """Remove a preferred activity."""
        auth.ensure_self_or_admin(member_id)
        with db.transaction() as cur:
            services.remove_activity(cur, member_id, activity_type_id)
        return "", 204

@lookups_ns.route("/activity-types")
class ActivityTypes(Resource):
    @auth.require_auth()
    def get(self):
        with db.transaction() as cur:
            rows = db.run_proc(cur, "usp_ActivityType_Read")
        return [{"activityTypeId": r["ActivityTypeID"], "name": r["ActivityName"]} for r in rows]

@lookups_ns.route("/locations")
class Locations(Resource):
    @auth.require_auth()
    def get(self):
        with db.transaction() as cur:
            rows = db.run_proc(cur, "usp_Location_Read")
        return [{"locationId": r["LocationID"], "city": r["City"], "country": r["Country"]} for r in rows]

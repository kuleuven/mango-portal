from flask import current_app, session, Flask

import mango_portal.irods_session_pool as irods_session_pool
import mango_portal.signals as signals
import logging
from mango_lib.irods.auth import get_zone_operator_session

# catch signal from user login sessions to
# attach the mango_admin group
# to insert/update name/email from openid session

logger = logging.getLogger(__name__)

def init_app(app: Flask):
    """Initialize the user_tantra plugin."""
    from .realm import user_tantra_realm_bp
    app.register_blueprint(user_tantra_realm_bp)
    signals.session_pool_user_session_created.connect(enrich_irods_session_listener)

def enrich_irods_session_listener(sender, **parameters):
    if irods_session_pool.has_irods_session(parameters["username"]):
        logger.info(f"Found existing session for user {parameters['username']}, enriching it with mango_portal_admin role and openid metadata if available")
        mango_irods_session = irods_session_pool.get_irods_session(
            parameters["username"]
        )

        # Add role mango_portal_admin if eligible
        mango_admins = current_app.config.get("MANGO_ADMINS", [])
        if parameters["username"] in mango_admins:
            if hasattr(mango_irods_session, "roles"):
                mango_irods_session.roles.append("mango_portal_admin")
            else:
                mango_irods_session.roles = ["mango_portal_admin"]
            logger.info(f"User has role portal admin")

        # Get the current realm if set in the regular session and add it to the irods_session
        if (realm:=session.get("realm", None)) and not hasattr(mango_irods_session, "realm"):
            mango_irods_session.realm = realm 
        
        # @TODO: move this part out to kuleuven specific plugins
        # and replace with a configurable list of functions to call receiving the mango_irods_session object
        # see if we can find the user name and email in the irods_session to set as metadata, but only in the case of not impersonating
        openid_user_name = getattr(mango_irods_session, "openid_user_name", "")
        if openid_user_name and "impersonating" not in openid_user_name:
            zone_operator = get_zone_operator_session(parameters["zone"])
            user_object = zone_operator.users.get(parameters["username"])
            for openid_attr, user_meta in {
                "openid_user_name": "name",
                "openid_user_email": "email",
            }.items():
                if hasattr(mango_irods_session, openid_attr):
                    user_has_attr = False
                    for avu in user_object.metadata.items():
                        if avu.name == user_meta:
                            user_has_attr = True
                            logger.info(
                                f"Existing {user_meta}: {avu.name} = {avu.value}"
                            )
                            break
                    if not user_has_attr:
                        logger.info(
                            f"Setting extra metadata for user {parameters['username']}: {user_meta} = {getattr(mango_irods_session, openid_attr)}"
                        )
                        user_object.metadata.add(
                            user_meta, getattr(mango_irods_session, openid_attr)
                        )
                else:
                    logger.info(f"No openid data found: {openid_attr}")

            logger.info(f"Enriched user session for {parameters['username']}")
    else:
        logger.info(
            f"No session found for user {parameters['username']}, this should not happen"
        )


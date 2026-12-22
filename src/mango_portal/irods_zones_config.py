import ssl

DEFAULT_IRODS_PARAMETERS = {
    "port": 1247,
    "irods_authentication_scheme": "native",
    "irods_zone_name": "tempZone",
    "irods_cwd": "/tempZone/home",
}

ssl_context = ssl.create_default_context(
    purpose=ssl.Purpose.SERVER_AUTH, cafile=None, capath=None, cadata=None
)

DEFAULT_SSL_PARAMETERS = {}

# Dict of irods zones
irods_zones = {
    "tempZone": {
        "parameters": {
            "host": "localhost",
            "zone": "tempZone",
        },
        "ssl_settings": {},
        "admin_users": [],
        "logo": "mango-logo.png",  # path in static folder
    },
}

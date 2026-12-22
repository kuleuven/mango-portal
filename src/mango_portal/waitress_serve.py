# -*- coding: utf-8 -*-

import logging
import os
import signal
import time

from waitress.server import create_server

import mango_portal.irods_session_pool as irods_session_pool
from mango_portal import app

if __name__ == '__main__':

    logger = logging.getLogger("waitress")
    logger.setLevel(logging.INFO)
    service_port = str(os.environ.get("SERVICE_PORT", 80))

    # register a shutdown function
    def handle_sig(sig, frame):
        global mango_server
        logger.warning(f"Got signal {sig}, start shutdown of mango server...")
        # stop cleaning old sessions
        logger.warning(f"Stopping cleanup thread ...")
        irods_session_pool.cleanup_old_sessions_thread.stop()
        # wait for thethread to be stopped, it runs in a sleep(1) infinite loop
        time.sleep(2)
        # close all iRODS sessions
        logger.warning("Removing sessions")
        for session_id in list(irods_session_pool.irods_user_sessions):
            irods_session_pool.remove_irods_session(session_id)
            logger.warning(f"Removed sesssion {session_id}")
        # close server if run from waitress script
        try:
            mango_server.close()
        except Exception:
            logger.warning(f"Failed to close mango server: {e}")
            

    for sig in (signal.SIGTERM, signal.SIGQUIT, signal.SIGHUP):
        signal.signal(sig, handle_sig)

    mango_server = create_server(app, host="*", port=service_port, threads=64, max_request_body_size=100*1024*1024*1024)
    mango_server.run()

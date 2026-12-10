# Copyright (C) 2018-2026 by xcentaurix
# License: GNU General Public License v3.0


import os
from urllib.parse import urljoin
from twisted.internet import reactor

from .WebRequestsAsync import WebRequestsAsync
from .Debug import logger
from .__init__ import _
from .FileProgress import FileProgress
from .DelayTimer import DelayTimer


class PiconDownloadProgress(FileProgress):

    def __init__(self, session, picon_set_url, picons, picon_dir):
        logger.info("...")
        self.picon_set_url = picon_set_url
        self.picons = picons
        self.picon_dir = picon_dir
        self.web_client = WebRequestsAsync()
        self.closed = False    # set by close(): what is still being loaded is ignored when it arrives
        self.started = False
        FileProgress.__init__(self, session)
        self.setTitle(_("Picon Download") + " ...")
        self.onShow.append(self.onDialogShow)
        self.total_files = 0
        self.execution_list = self.picons
        self.status = _("Initializing") + " ..."

    def isClosed(self):
        return self.closed is not False    # None once enigma2 has torn the screen down

    def close(self, *args):
        self.closed = True
        FileProgress.close(self, *args)

    def onDialogShow(self):
        logger.info("...")
        # also called when the screen is shown again, after "Continue in background" or another screen on top of it:
        # the download is under way then, starting it again would download a second picon at the same time
        if not self.started:
            self.started = True
            self.execPiconDownloadProgress()

    def doFileOp(self, entry):
        picon = entry
        self.file_name = picon
        self.updateProgress()
        url = None
        try:
            picon_set_url = self.picon_set_url
            if not picon_set_url.endswith('/'):
                picon_set_url += '/'
            url = urljoin(picon_set_url, picon)

            download_file = os.path.join(self.picon_dir, picon)

            logger.debug("url: %s, download_file: %s", url, download_file)

            downloader = self.web_client.downloadFileAsync(url, download_file)
            # the downloader calls back in its own thread, the screen is drawn in the main thread
            downloader.addCallback(lambda result: reactor.callFromThread(self.downloadSuccess, result))
            downloader.addErrback(lambda error: reactor.callFromThread(self.downloadError, error, url))
            downloader.start()
        except Exception as e:
            logger.error("Error in downloadFile: %s", e)
            self.downloadError(str(e), url if url else "unknown")

    def downloadSuccess(self, _result=None):
        if self.isClosed():
            return
        self.nextFileOp()

    def downloadError(self, result, url):
        if self.isClosed():
            return
        logger.warning("url: %s, result: %s", url, result)
        self.nextFileOp()

    def execPiconDownloadProgress(self):
        logger.debug("...")
        if self.total_files == 0:
            self.total_files = len(self.execution_list)
        self.updateProgress()
        DelayTimer(10, self.nextFileOp)

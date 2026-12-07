from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lumi_memory import voice_ipc


class LocalVoiceTransportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="voice-ipc-")
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "voice.sock"

    def test_private_round_trip_and_cleanup(self):
        with voice_ipc.listen(self.path) as server:
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
            with voice_ipc.connect(self.path) as client, voice_ipc.accept(server) as peer:
                voice_ipc.send(client, {"transcript": "amostra sintética"})
                self.assertEqual(voice_ipc.receive(peer), {"transcript": "amostra sintética"})
                voice_ipc.send(peer, {"state": "ready"})
                self.assertEqual(voice_ipc.receive(client), {"state": "ready"})
        self.assertFalse(self.path.exists())

    def test_rejects_public_parent_and_wont_replace_listener(self):
        with voice_ipc.listen(self.path):
            with self.assertRaises(OSError), voice_ipc.listen(self.path):
                self.fail("did replace listener")
        self.path.parent.chmod(0o755)
        with self.assertRaises(PermissionError), voice_ipc.listen(self.path):
            self.fail("did bind into public directory")

    def test_rejects_invalid_or_oversized_packets_without_echoing_them(self):
        with voice_ipc.listen(self.path) as server:
            with voice_ipc.connect(self.path) as client, voice_ipc.accept(server) as peer:
                with self.assertRaises(ValueError):
                    voice_ipc.send(client, {"text": "a" * voice_ipc.MAX_PACKET})
                client.send(b"[" * (voice_ipc.MAX_PACKET + 1))
                with self.assertRaisesRegex(ValueError, "packet size"):
                    voice_ipc.receive(peer)
                client.send(b"private test fixture")
                with self.assertRaisesRegex(ValueError, "^invalid local voice packet$"):
                    voice_ipc.receive(peer)

    def test_dispatch_requires_matching_classification_to_release_guest(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from types import SimpleNamespace
        from uuid import uuid4

        from lumi_memory.voice_dispatch import LocalUtteranceDispatch

        request_id = str(uuid4())
        recognizer = SimpleNamespace(text="synthetic question")

        def dispatch(route, reply_request):
            with voice_ipc.listen(self.path) as server, ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(LocalUtteranceDispatch(self.path), request_id, recognizer, Event())
                with voice_ipc.accept(server) as peer:
                    self.assertEqual(voice_ipc.receive(peer), {
                        "phase": "classify",
                        "request_id": request_id,
                        "transcript": "synthetic question",
                    })
                    voice_ipc.send(peer, {
                        "phase": "classified", "request_id": reply_request, "route": route,
                    })
                return pending.result()

        self.assertTrue(dispatch("guest", request_id))
        self.assertFalse(dispatch("private", request_id))
        self.assertFalse(dispatch("confirm", request_id))
        with self.assertRaises(ValueError):
            dispatch("guest", str(uuid4()))

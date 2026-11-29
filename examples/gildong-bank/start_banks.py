from threading import Thread
from rpa_server import open_bank

if __name__ == "__main__":
    with open_bank("mock_bank.html", 8765) as rpa, open_bank("gildong_bank.html", 8766) as gildong:
        worker = Thread(target=gildong.serve_forever)
        worker.start()
        try:
            rpa.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            gildong.shutdown()
            worker.join()

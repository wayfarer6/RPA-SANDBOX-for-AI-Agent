from rpa_server import open_bank

if __name__ == "__main__":
    with open_bank("gildong_bank.html", 8766) as server:
        server.serve_forever()

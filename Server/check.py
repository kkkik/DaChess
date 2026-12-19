"""Integration test against a local, empty service."""
import json
from urllib.request import Request, urlopen


def send(**body):
    request = Request("http://127.0.0.1:9000/match", json.dumps(dict(ply=0) | body).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=4) as response:
        return json.load(response)


assert "error" in send(name="")
a = send(name="لاعب")["token"]
second = send(name="Guest")
b = second["token"]
first = send(token=a)
assert first["start"] == second["start"] and first["side"] != second["side"]
white, black = (a, b) if first["side"] == 0 else (b, a)
assert "error" in send(token=black, move={"from": 48, "to": 40})
assert "error" in send(token=white, move={"from": 99, "to": -1})
for square in range(8, 16):
    move = {"from": square, "to": square + 8}
    if "error" not in send(token=white, move=move):
        break
assert send(token=white, move=move)["moves"] == [move]
assert send(token=black)["moves"] == [move]
assert send(token=white, leave=True)["ended"]
assert send(token=black, ply=1)["ended"]
send(token=black, leave=True)
print("Matched, validated, replayed and disconnected two guests.")
import time
one = send(name="One", tempo={"seconds": 1, "increment": 0})["token"]
other = send(name="Other", tempo={"seconds": 300, "increment": 0})
assert "opponent" not in other
two = send(name="Two", tempo={"seconds": 1, "increment": 0})
assert two["opponent"] == "One" and two["clock"]["black"] == 1
time.sleep(1.1)
assert send(token=one)["clock"]["white"] == 0
for token in (one, other["token"], two["token"]):
    send(token=token, leave=True)
print("Clock pairing and server timeout passed.")

standard = send(name="First", variant="standard")
smart = send(name="Second", variant="intelligence")
assert "opponent" not in smart
third = send(name="Third", variant="standard")
assert third["opponent"] == "First" and third["start"] == 518
resigned = send(token=third["token"], resign=True)
assert resigned["resigned"] == third["side"]
assert send(token=standard["token"])["resigned"] == third["side"]
assert send(token=third["token"], resign=True)["resigned"] == third["side"]
fourth = send(name="Fourth", variant="intelligence")
assert fourth["opponent"] == "Second" and fourth["variant"] == "intelligence"
for guest in (standard, smart, third, fourth):
    send(token=guest["token"], leave=True)
print("Separate queues and confirmed resignation passed.")

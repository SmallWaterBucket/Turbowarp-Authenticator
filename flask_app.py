import secrets

from flask import Flask, render_template
from primes.primes import is_prime, generate_prime
import random

import random

app = Flask(__name__)


@app.route("/random-32")
def random():
    seed = secrets.token_hex(32)
    return render_template("main.html", seed = seed)

import os

from flask import Flask

app = Flask(__name__)


@app.route('/about', methods=['GET'])
def about():
    version = os.environ.get('APP_VERSION')

    return {'version': version}


@app.route('/secrets', methods=['GET'])
def secrets():
    creds = dict()

    creds['db_password'] = os.environ.get('DB_PASSWORD')
    creds['app_token'] = os.environ.get('APP_TOKEN')

    # default location for mounted secrets are /run/secrets/<secret_name>
    with open('/run/secrets/api_key',
              'r') as file:
        creds['api_key'] = file.read()
        file.close()

    # let's get second key from the custom path
    with open('/api_key.txt', 'r') as file:
        creds['api_key_v2'] = file.read()
        file.close()

    return {'creds': creds}

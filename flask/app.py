import os

from flask import Flask, request
from psycopg_pool import ConnectionPool


def connect_db():
    """Create a connection pool to connect to Postgres"""
    db_host = os.environ.get('DB_HOST')
    db_database = os.environ.get('DB_DATABASE')
    db_user = os.environ.get('DB_USER')
    db_password = os.environ.get('DB_PASSWORD')

    url = f'host = {db_host} dbname = {db_database} user= {db_user} \
    password = {db_password}'

    pool = ConnectionPool(url)
    pool.wait()

    return pool


pool = connect_db()
app = Flask(__name__)


@app.route('/about', methods=['GET'])
def about():
    version = os.environ.get('APP_VERSION')

    return {'version': version}, 200


@app.route('/secrets', methods=['GET'])
def secrets():
    credentials = dict()

    credentials['db_password'] = os.environ.get('DB_PASSWORD')
    credentials['app_token'] = os.environ.get('APP_TOKEN')

    # default location for mounted secrets are /run/secrets/<secret_name>
    with open('/run/secrets/api_key',
              'r') as file:
        credentials['api_key'] = file.read()
        file.close()

    # let's get second key from the custom path
    with open('/api_key.txt', 'r') as file:
        credentials['api_key_v2'] = file.read()
        file.close()

    return {'creds': credentials}, 200


@app.route('/config', methods=['GET'])
def config():
    config_dev = dict()

    with open('/config-dev-v2.yaml', 'r') as conf_file:
        config_dev['config_dev'] = conf_file.read()
        conf_file.close()

    with open('/config-dev-v2.yaml') as conf_file_v2:
        config_dev['config_dev_v2'] = conf_file_v2.read()
        conf_file_v2.close()

    return config_dev, 200


@app.route('/volumes', methods=['GET', 'POST'])
def volumes():
    filename = '/data/test.txt'

    if request.method == 'POST':
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w') as file:
            file.write('Customer Data')
            file.close()
        return 'saved', 201
    else:
        data = None
        with open(filename, 'r') as file:
            data = file.read()
            file.close()
        return data, 200


def save_items(priority, task, table, connection_pool):
    with connection_pool.connection() as conn:
        with conn.cursor() as cur:
            query = f'INSERT INTO {table} (priority, task) VALUES (%s, %s)'
            cur.execute(query, (priority, task))
            conn.commit()


def get_items(table, connection_pool):
    with connection_pool.connection() as conn:
        with conn.cursor() as cur:
            query = f'SELECT item_id, priority, task FROM {table}'
            cur.execute(query)

            items = []
            for rec in cur:
                item = {
                    'id': rec[0],
                    'priority': rec[1],
                    'task': rec[2]
                }
                items.append(item)
            return items


@app.route('/item', methods=['POST', 'GET'])
def items():
    match request.method:
        case 'POST':
            req = request.get_json()
            save_items(req['priority'], req['task'], 'item', pool)

            return {'message':  'Item saved'}, 201
        case  'GET':
            items = get_items('item', pool)

            return items, 200
        case _:
            return {'message': 'method not allowed'}, 405

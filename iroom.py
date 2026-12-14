#!/usr/bin/python
# -*- coding: utf-8 -*- 

from flask import Flask, url_for, session, render_template, Response, request, flash, redirect, abort, jsonify
from flaskext.mysql import MySQL
import json
import time


mysql = MySQL()

app = Flask(__name__)
app.config.from_object(__name__)
app.config.from_envvar('IROOM_SETTINGS', silent=True)
mysql.init_app(app)
last_value = [0,0,0,0,0]

def event_sensor():
	while True:		   
		conn = mysql.connect()
		cursor = conn.cursor()
		cursor.execute ("select valor from sensors where nombre='temperature' order by time desc")
		temperatura = int(cursor.fetchone()[0])
		if temperatura != last_value[0]:
			sensor = {"tipo":"temperatura", "valor":temperatura}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[0] = temperatura
			 
		# PARTE 2A: RESTO DE SENSORES POR SSE
		cursor.execute ("select valor from sensors where nombre='humidity' order by time desc")
		humedad = int(cursor.fetchone()[0])
		if humedad != last_value[1]:
			sensor = {"tipo":"humedad", "valor":humedad}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[1] = humedad

		cursor.execute ("select valor from sensors where nombre='light' order by time desc")
		luz = int(cursor.fetchone()[0])
		if luz != last_value[2]:
			sensor = {"tipo":"luz", "valor":luz}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[2] = luz

		cursor.execute ("select valor from sensors where nombre='sound' order by time desc")
		sonido = int(cursor.fetchone()[0])
		if sonido != last_value[3]:
			sensor = {"tipo":"sonido", "valor":sonido}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[3] = sonido

		cursor.execute ("select valor from sensors where nombre='motion' order by time desc")
		movimiento = int(cursor.fetchone()[0])
		if movimiento != last_value[4]:
			sensor = {"tipo":"movimiento", "valor":movimiento}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[4] = movimiento

		cursor.close()
		conn.close()
		time.sleep(1)

	   
@app.route('/update_sensor')
def sse_request():	  
	return Response(event_sensor(), mimetype='text/event-stream')
	  
@app.route('/')
def main(): 
	return render_template('index.html')
		
@app.route('/sensors')
def sensors():
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	return render_template('sensors.html')


# MEJORA OPCIONAL: EVOLUCIÓN HISTÓRICA DE SENSORES
@app.route('/historico')
def historico():
	if not session.get('logged_in'):
		return redirect(url_for('login'))

	nombres_validos = {
		'temperature': 'Temperatura',
		'humidity': 'Humedad',
		'light': 'Nivel de Luz',
		'sound': 'Nivel de Sonido',
		'motion': 'Movimiento'
	}
	sensor_actual = request.args.get('sensor', 'temperature')
	if sensor_actual not in nombres_validos:
		sensor_actual = 'temperature'

	conn = mysql.connect()
	cursor = conn.cursor()
	cursor.execute("SELECT valor, time FROM sensors WHERE nombre=%s ORDER BY time DESC LIMIT 15", (sensor_actual,))
	filas = cursor.fetchall()
	cursor.close()
	conn.close()

	registros = []
	for fila in filas:
		hora_str = fila[1].strftime('%Y-%m-%d %H:%M:%S') if hasattr(fila[1], 'strftime') else str(fila[1])
		registros.append((int(fila[0]), hora_str))

	# Invertimos el orden para que la gráfica vaya de más antiguo a más reciente
	registros_cronologicos = list(reversed(registros))
	etiquetas = [r[1].split(' ')[-1] for r in registros_cronologicos]
	valores = [r[0] for r in registros_cronologicos]

	return render_template(
		'historico.html',
		sensor_actual=sensor_actual,
		nombre_bonito=nombres_validos[sensor_actual],
		registros=registros,
		etiquetas=etiquetas,
		valores=valores
	)


# PARTE 2B: FUNCIONALIDAD RECORTADORA DE URL
@app.route('/URL/<codigo>')
def acortador_url(codigo):
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	conn = mysql.connect()
	cursor = conn.cursor()
	cursor.execute("SELECT url FROM urls WHERE codigo=%s", (codigo,))
	fila = cursor.fetchone()
	cursor.close()
	conn.close()
	if fila is not None:
		return redirect(fila[0])
	else:
		return redirect(url_for('main'))


@app.route('/login', methods=['GET', 'POST'])
def login():
	error = None
	if request.method == 'POST':
		if request.form['username'] != app.config['USERNAME']:
			error = 'Invalid username'
		elif request.form['password'] != app.config['PASSWORD']:
			error = 'Invalid password'
		else:
			session['logged_in'] = True
			flash('Has entrado en la sesion')
			return redirect(url_for('sensors'))
	return render_template('login.html', error=error)


@app.route('/logout')
def logout():
	session.pop('logged_in', None)
	flash('Has salido de la sesion')
	return redirect(url_for('main'))


@app.route('/iluminacion')
def iluminacion():
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	return render_template('iluminacion.html')
	

@app.route('/setcolor', methods=['GET'])
def setcolor():
	color = request.args.get('color')
	if color:
		red = int('0x' + color[1:3], 16)
		green = int('0x' + color[3:5], 16)
		blue = int('0x' + color[5:7], 16)

		conn = mysql.connect()
		cursor = conn.cursor()
		cursor.execute("INSERT INTO sensors (nombre, valor) VALUES (%s, %s)", ('red', red))
		cursor.execute("INSERT INTO sensors (nombre, valor) VALUES (%s, %s)", ('green', green))
		cursor.execute("INSERT INTO sensors (nombre, valor) VALUES (%s, %s)", ('blue', blue))
		conn.commit()
		cursor.close()
		conn.close()
	return jsonify(color=color)


if __name__=='__main__':
	with app.test_request_context():
		app.debug = True
		app.run(host ='0.0.0.0')


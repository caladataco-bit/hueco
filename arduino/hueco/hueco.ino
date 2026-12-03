// C++ code
//
// HUECO - sensor de plaza de aparcamiento (IoT Challenge)
// Comandos por el puerto serie (un caracter cada uno):
//   0 -> ACK;BOARD=HUECO   (saludo)
//   1 -> DIST_CM:<cm>      (distancia que mide el sensor)
//   2 -> OCUPADA:<0 o 1>   (1 = hay coche)
//   otro -> ERR Unknown

// Pines (cambialos si tu montaje es distinto)
const int TRIG = 8;
const int ECHO = 9;
const int LED_VERDE = 6;
const int LED_ROJO = 4;

const int UMBRAL_CM = 40;   // bajos de un coche: 10-30 cm. A menos de 40 cm hay coche

char option;

void setup() {
  Serial.begin(9600);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_ROJO, OUTPUT);
  digitalWrite(LED_VERDE, HIGH);   // al encender: plaza libre
  digitalWrite(LED_ROJO, LOW);
}

// Mide la distancia en cm con el HC-SR04 (0 si no hay eco)
int medirDistancia() {
  digitalWrite(TRIG, LOW);
  delay(2);
  digitalWrite(TRIG, HIGH);   // pulso de 10 milisegundos
  delay(10);
  digitalWrite(TRIG, LOW);

  float duracion = pulseIn(ECHO, HIGH, 30000);   // ida y vuelta, en microsegundos
  int distancia = round(duracion * 0.0343 / 2);  // sonido: 0.0343 cm/us, /2 por ida y vuelta
  return distancia;
}

void loop() {
  // 1) En cada vuelta: medir y encender el LED que toca
  int distancia = medirDistancia();
  static int ultima = 999; bool valida = (distancia > 0 && distancia < 300); if (valida) ultima = distancia; bool ocupada = valida ? (distancia < UMBRAL_CM) : (ultima < 15);  // sin eco: si lo ultimo era muy cerca, el coche esta pegado (sigue ocupada)

  if (ocupada) {
    digitalWrite(LED_VERDE, LOW);
    digitalWrite(LED_ROJO, HIGH);
  } else {
    digitalWrite(LED_VERDE, HIGH);
    digitalWrite(LED_ROJO, LOW);
  }

  // 2) Si ha llegado un comando, contestar
  if (Serial.available() > 0) {
    option = Serial.read();

    if (option == '0') {
      Serial.println("ACK;BOARD=HUECO");
    }
    else if (option == '1') {
      Serial.print("DIST_CM:");
      Serial.println(distancia);
    }
    else if (option == '2') {
      Serial.print("OCUPADA:");
      Serial.println(ocupada);
    }
    else if (option == '\n' || option == '\r') {
      // el Enter del Monitor Serie: no se contesta
    }
    else {
      Serial.println("ERR Unknown");
    }
  }

  delay(100);   // pausa corta entre medidas
}

#include <Arduino.h>
#include <DHT.h>
#include <math.h>
#include <string.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <esp_task_wdt.h>
#include <esp_idf_version.h>

#ifndef SECURITY_DETECT_FROZEN_DHT
#define SECURITY_DETECT_FROZEN_DHT 0
#endif

// ClasseAir+ V3 : LCD 20x4, voyants et messages lisibles.
// Estimation locale et classement pedagogique : pas encore de ML ni MQTT.
// CO2 et temperature interieure sont synthetiques.
// DHT22 regle la temperature EXTERIEURE et l'humidite de reference.
// Python/MQTT/ML restent les etapes suivantes du projet.

constexpr uint8_t PIN_DHT = 4;
constexpr uint8_t PIN_START = 32;
constexpr uint8_t PIN_WINDOW = 33;
constexpr uint8_t PIN_WIDE = 27;
constexpr uint8_t PIN_AC_BUTTON = 26;
constexpr uint8_t PIN_AC_LED = 25;
constexpr uint32_t SAMPLE_MS = 5000;
constexpr uint32_t ANALYSIS_MS = 120000;
constexpr uint32_t DEBOUNCE_MS = 50;
// Tentatives independantes du rythme des mesures CO2.
constexpr uint32_t DHT_INTERVAL_MS = 2500;
constexpr uint32_t DHT_MAX_AGE_MS = 10000;
uint32_t lastDhtAttempt = 0, lastDhtSuccess = 0;
bool haveDhtReading = false;
bool initializationComplete = false;
bool watchdogReady = false;
uint8_t dhtFailures = 0;
double externalHumidity = NAN;
char dhtStatus[24] = "INITIALISATION";
#if SECURITY_DETECT_FROZEN_DHT
double previousFrozenTemperature = NAN, previousFrozenHumidity = NAN;
uint8_t identicalDhtReadings = 0;
#endif
constexpr double OUTSIDE_PPM = 450.0;
constexpr double INITIAL_PPM = 1500.0;
constexpr double TARGET_PPM = 800.0;
constexpr double HIGH_PPM = 1200.0;
constexpr uint8_t PIN_OCCUPANTS = 35, PIN_ROOM = 13;
const int ROOM_CAPACITY[3]={20,35,60};
const double ROOM_VOLUME[3]={90,150,240};
uint8_t roomIndex=1; // salle S2 au demarrage
int actualOccupants=0;
int pendingOccupants=0;
uint32_t occupantsChangedAt=0;
double indoorTemperature=27.0;
double outsideTemperature=30.0;
bool compressorOn=false;
// Le potentiometre PRESENCE regle maintenant l'effectif de la salle simulee.
constexpr double CO2_M3_PER_PERSON_SECOND = 0.000005;
// Valeurs purement pedagogiques, non mesures reelles d'une salle.
constexpr double ACH_CLOSED = 0.4;
constexpr double ACH_PARTIAL = 4.0;
constexpr double ACH_WIDE = 12.0;

DHT dht(PIN_DHT, DHT22);
LiquidCrystal_I2C lcd(0x27, 20, 4);
constexpr uint8_t PIN_PAGE = 14, PIN_GROUP = 34;
constexpr uint8_t PIN_GREEN = 18, PIN_AMBER = 19, PIN_RED = 23;
uint8_t pageIndex = 0;
uint32_t lastScreen = 0;
double lastTemperature = NAN, lastHumidity = NAN;
bool sensorsOK = false;
bool localEstimateAvailable = false;
double localEstimateMinutes = 0;
double regressionT[32], regressionC[32];
uint8_t regressionCount = 0;


// Entrees actives a LOW, grace a INPUT_PULLUP et au raccordement vers GND.
class DebouncedInput {
 public:
  explicit DebouncedInput(uint8_t pin) : pin_(pin) {}
  void begin() {
    pinMode(pin_, INPUT_PULLUP);
    raw_ = stable_ = digitalRead(pin_);
    changedAt_ = millis();
  }
  bool update(uint32_t now) {
    bool value = digitalRead(pin_);
    if (value != raw_) { raw_ = value; changedAt_ = now; }
    if (stable_ != raw_ && uint32_t(now - changedAt_) >= DEBOUNCE_MS) {
      stable_ = raw_;
      return true;
    }
    return false;
  }
  bool active() const { return stable_ == LOW; }
 private:
  uint8_t pin_;
  bool raw_ = HIGH, stable_ = HIGH;
  uint32_t changedAt_ = 0;
};

DebouncedInput startButton(PIN_START), windowSwitch(PIN_WINDOW);
DebouncedInput wideSwitch(PIN_WIDE), acButton(PIN_AC_BUTTON);
DebouncedInput pageButton(PIN_PAGE), roomButton(PIN_ROOM);

double co2 = INITIAL_PPM;
bool acOn = false;
bool sessionActive = false;
bool analysisSent = false;
bool targetSent = false;
bool conflictTracking = false;
bool conflictSent = false;
uint8_t belowCount = 0;
uint32_t sequence = 0, sessionId = 0;
uint32_t lastPhysics = 0, lastSample = 0, startedAt = 0, conflictSince = 0;
double initialCO2 = INITIAL_PPM;

const char* windowName() {
  if (!windowSwitch.active()) return "fermee";
  return wideSwitch.active() ? "grande_ouverte" : "entrouverte";
}

void event(const char* name) {
  const char* message = name;
  if (!strcmp(name, "demarrage_v1_autonome")) message = "ClasseAir+ V3 pret. Lire le LCD. PAGE change l'ecran.";
  else if (!strcmp(name, "debut_aeration")) message = "Essai commence. Le calcul local arrive apres 2 minutes.";
  else if (!strcmp(name, "ouvrir_fenetre_avant_demarrage")) message = "Ouvrez la fenetre avant de demarrer.";
  else if (!strcmp(name, "changement_fenetre")) message = "Position de la fenetre modifiee.";
  else if (!strcmp(name, "essai_annule_ventilation_modifiee_redemarrer")) message = "Essai annule : ouverture modifiee. Appuyez sur DEPART.";
  else if (!strcmp(name, "essai_annule_fenetre_fermee")) message = "Essai annule : fenetre fermee.";
  else if (!strcmp(name, "clim_on_manuel")) message = "Climatisation ON (voyant bleu).";
  else if (!strcmp(name, "clim_off_manuel")) message = "Climatisation OFF.";
  else if (!strcmp(name, "conflit_clim_fenetre_depuis_120s")) message = "Conflit depuis 2 min : fenetre ouverte et clim ON. Arretez la clim si possible, maintenez l'aeration necessaire.";
  else if (!strcmp(name, "conseil_aerer_clim_ne_renouvelle_pas_air")) message = "CO2 eleve : ouvrir la fenetre. La clim ne renouvelle pas l'air.";
  else if (!strcmp(name, "cible_atteinte_3_mesures")) message = "CIBLE ATTEINTE : 3 mesures CO2 <= 800 ppm.";
  else if (!strcmp(name, "essai_annule_co2_invalide")) message = "Mesure invalide : estimation suspendue.";
  else if (!strcmp(name, "120_secondes_donnees_pretes_pour_python")) message = "2 minutes ecoulees. Estimation locale disponible ou refus explique sur LCD.";
  Serial.printf("[%lus] %s\n", (unsigned long)(millis()/1000), message);
}

bool dhtHealthy(uint32_t now);

void evolveCO2(uint32_t now) {
  double dt = uint32_t(now - lastPhysics) / 1000.0;
  lastPhysics = now;
  double ach = !windowSwitch.active() ? ACH_CLOSED
               : (wideSwitch.active() ? ACH_WIDE : ACH_PARTIAL);
  double lambda = ach / 3600.0; // s^-1
  double source = actualOccupants * CO2_M3_PER_PERSON_SECOND
                  * 1000000.0 / ROOM_VOLUME[roomIndex]; // ppm/s
  // Solution exacte pour lambda et source constants sur ce pas.
  double equilibrium = OUTSIDE_PPM + source / lambda;
  co2 = equilibrium + (co2 - equilibrium) * exp(-lambda * dt);
  // Sans reference exterieure fiable, suspendre le modele thermique.
  if (!dhtHealthy(now)) { compressorOn=false; return; }
  // Thermostat simplifie : consigne 24 C, reprise au-dessus de 24,5 C.
  if (!acOn) compressorOn=false;
  else if (indoorTemperature>=24.5) compressorOn=true;
  else if (indoorTemperature<=24.0) compressorOn=false;
  // Modele thermique de demonstration : air exterieur + occupants + refroidissement.
  double k= !windowSwitch.active() ? 0.0005
            : (wideSwitch.active() ? 0.006 : 0.0025); // s^-1
  double heat=actualOccupants*0.0002*150.0/ROOM_VOLUME[roomIndex]; // C/s
  double cool=compressorOn ? 0.035*150.0/ROOM_VOLUME[roomIndex] : 0.0;
  double thermalEquilibrium=outsideTemperature+(heat-cool)/k;
  indoorTemperature=thermalEquilibrium
      +(indoorTemperature-thermalEquilibrium)*exp(-k*dt);

}

void startSession(uint32_t now) {
  if (!windowSwitch.active()) {
    event("ouvrir_fenetre_avant_demarrage");
    return;
  }
  ++sessionId;
  sessionActive = true;
  analysisSent = targetSent = false;
  belowCount = 0;
  startedAt = now;
  lastSample = now; // aligner les mesures sur le depart : 5,10,...,120 s
  initialCO2 = co2;
  pageIndex = 0;
  regressionCount = 1; regressionT[0] = 0; regressionC[0] = co2;
  localEstimateAvailable = false;
  event("debut_aeration");
  // Pas de remise artificielle du CO2 : redemarrer la simulation pour revenir a 1500.
}

// Demonstration locale : OLS sur 2 min. Le service Python sera la reference.
void computeLocalEstimate() {
  localEstimateAvailable = false;
  if (regressionCount < 20 || !sensorsOK) return;
  double st=0, sc=0, stt=0, stc=0;
  for (uint8_t i=0;i<regressionCount;i++) {
    st+=regressionT[i]; sc+=regressionC[i];
    stt+=regressionT[i]*regressionT[i];
    stc+=regressionT[i]*regressionC[i];
  }
  double n=regressionCount, denominator=n*stt-st*st;
  if (denominator<=0) return;
  double slope=(n*stc-st*sc)/denominator;
  double drop=regressionC[0]-regressionC[regressionCount-1];
  if (slope>=-0.05 || drop<100 || co2<=TARGET_PPM) return;
  localEstimateMinutes=(TARGET_PPM-co2)/slope/60.0;
  localEstimateAvailable=isfinite(localEstimateMinutes)
      && localEstimateMinutes>0 && localEstimateMinutes<=120;
}

void screenLine(uint8_t row, const char* value) {
  char padded[21];
  snprintf(padded, sizeof(padded), "%-20.20s", value);
  lcd.setCursor(0,row); lcd.print(padded);
}

int requestedGroup() { return int(analogRead(PIN_GROUP) * 70L / 4095L); }

// Estimation physique de demonstration, PAS un classement ML.
int chooseRoom(int students, double& predicted) {
  const int capacities[3]={20,35,60};
  const double volumes[3]={90,150,240};
  int best=-1; predicted=1e9;
  for (int i=0;i<3;i++) {
    if (students<=0 || students>capacities[i]) continue;
    const double lambda=4.0/3600.0;
    double source=students*CO2_M3_PER_PERSON_SECOND*1000000.0/volumes[i];
    // Meme situation de reference : depart450ppm,60min,4 renouvellements/h.
    double value=OUTSIDE_PPM+(source/lambda)*(1-exp(-lambda*3600));
    if (value<=HIGH_PPM && value<predicted) { best=i; predicted=value; }
  }
  return best;
}

void refreshScreen(uint32_t now) {
  char line[64];
  if (pageIndex==0) {
    snprintf(line,sizeof line,"S%d CO2:%4.0fppm",roomIndex+1,co2); screenLine(0,line);
    snprintf(line,sizeof line,"T:%4.1fC N:%02d F:%s",indoorTemperature,actualOccupants,
        !windowSwitch.active()?"FER":(wideSwitch.active()?"GDE":"ENT")); screenLine(1,line);
    snprintf(line,sizeof line,"Clim:%s Cible:800",acOn?"ON":"OFF"); screenLine(2,line);
    if (!haveDhtReading && dhtFailures==0) screenLine(3,"DHT: INITIALISATION");
    else if (!dhtHealthy(now)) screenLine(3,!strcmp(dhtStatus,"TIMEOUT")
      ? "DHT: PAS DE REPONSE" : "DHT: LECTURE ERREUR");
    else if (!sensorsOK) screenLine(3,"CO2 HORS PLAGE");
    else if (dhtFailures>0) screenLine(3,"DHT: NOUVEL ESSAI");
    else if (actualOccupants>ROOM_CAPACITY[roomIndex]) screenLine(3,"CAPACITE DEPASSEE");
    else if (targetSent && sessionActive) screenLine(3,"CIBLE ATTEINTE");
    else if (sessionActive && !analysisSent) {
      int remaining=uint32_t(now-startedAt)>=ANALYSIS_MS?0:
        int((ANALYSIS_MS-uint32_t(now-startedAt)+999)/1000);
      snprintf(line,sizeof line,"Calcul dans %3d s",remaining); screenLine(3,line);
    } else if (sessionActive && localEstimateAvailable) {
      snprintf(line,sizeof line,"Est.init.: %.1f min",localEstimateMinutes); screenLine(3,line);
    } else if (sessionActive && analysisSent) screenLine(3,"BAISSE INSUFFISANTE");
    else screenLine(3,co2>HIGH_PPM?"AERER puis DEPART":"DEPART lance essai");
  } else if (pageIndex==1) {
    snprintf(line,sizeof line,"S%d CLIM:%s Cons:24C",roomIndex+1,acOn?"ON":"OFF"); screenLine(0,line);
    snprintf(line,sizeof line,"T:%4.1fC Ext:%4.1fC",indoorTemperature,outsideTemperature); screenLine(1,line);
    snprintf(line,sizeof line,"F:%s N:%02d",windowName(),actualOccupants); screenLine(2,line);
    if (!haveDhtReading && dhtFailures==0) screenLine(3,"DHT: INITIALISATION");
    else if (!dhtHealthy(now)) screenLine(3,!strcmp(dhtStatus,"TIMEOUT")
      ? "DHT: PAS DE REPONSE" : "DHT: LECTURE ERREUR");
    else if (!sensorsOK) screenLine(3,"CO2 HORS PLAGE");
    else if (dhtFailures>0) screenLine(3,"DHT: NOUVEL ESSAI");
    else if (conflictSent) screenLine(3,"CONFLIT: couper clim");
    else if (acOn && windowSwitch.active()) screenLine(3,"Fen+clim: surveiller");
    else if (co2>HIGH_PPM) screenLine(3,"CO2 haut : AERER");
    else if (indoorTemperature>=26 && !acOn) screenLine(3,"CHAUD: bouton CLIM");
    else screenLine(3,acOn?"Regulation simulee":"Commande manuelle");
  } else {
    screenLine(0,"DIRECTION - DEMO");
    int group=requestedGroup(); double predicted;
    int room=chooseRoom(group,predicted);
    snprintf(line,sizeof line,"Groupe:%2d / 60min",group); screenLine(1,line);
    if (group==0) { screenLine(2,"Tourner GROUPE"); screenLine(3,"Choisir 1 a 70"); }
    else if (room<0) { screenLine(2,"AUCUNE SALLE ADAPTEE"); screenLine(3,"Capacite/CO2 refuses"); }
    else {
      snprintf(line,sizeof line,"Salle S%d / cap:%d",room+1,ROOM_CAPACITY[room]); screenLine(2,line);
      snprintf(line,sizeof line,"CO2 prevu:%4.0fppm",predicted); screenLine(3,line);
    }
  }
  // SECURITE: ne pas confondre l'initialisation avec un défaut capteur.
  digitalWrite(PIN_RED, initializationComplete && (!sensorsOK || co2>HIGH_PPM));
  digitalWrite(PIN_GREEN, sensorsOK && co2<=TARGET_PPM);
  digitalWrite(PIN_AMBER, sensorsOK && co2>TARGET_PPM && co2<=HIGH_PPM);
}

bool dhtHealthy(uint32_t now) {
  return haveDhtReading && dhtFailures < 3
    && uint32_t(now - lastDhtSuccess) <= DHT_MAX_AGE_MS;
}

void readDht(uint32_t now) {
  if (uint32_t(now-lastDhtAttempt) < DHT_INTERVAL_MS) return;
  lastDhtAttempt = now;
  float temperature=dht.readTemperature();
  float humidity=dht.readHumidity(); // meme trame, mise en cache par la bibliotheque
  bool valid = isfinite(temperature) && isfinite(humidity)
    && temperature>=-40 && temperature<=80 && humidity>=0 && humidity<=100;
#if SECURITY_DETECT_FROZEN_DHT
  // SECURITE: sous Wokwi une valeur constante est normale si le curseur ne bouge pas.
  if (valid) {
    if (temperature==previousFrozenTemperature && humidity==previousFrozenHumidity) {
      if (identicalDhtReadings<255) ++identicalDhtReadings;
    } else {
      previousFrozenTemperature=temperature;
      previousFrozenHumidity=humidity;
      identicalDhtReadings=1;
    }
    if (identicalDhtReadings>=5) valid=false;
  }
#endif
  initializationComplete=true;
  snprintf(dhtStatus,sizeof dhtStatus,"%s",valid ? "OK" : "LECTURE INVALIDE");
  if (valid) {
#if SECURITY_DETECT_FROZEN_DHT
    previousFrozenTemperature=temperature;
    previousFrozenHumidity=humidity;
#endif
    outsideTemperature=temperature;
    externalHumidity=humidity;
    lastDhtSuccess=millis(); haveDhtReading=true; dhtFailures=0;
  } else {
    if (dhtFailures<255) ++dhtFailures;
    // SECURITE: rendre TIMEOUT atteignable après un défaut persistant.
    if (dhtFailures>=3 || (haveDhtReading
        && uint32_t(now-lastDhtSuccess)>DHT_MAX_AGE_MS))
      snprintf(dhtStatus,sizeof dhtStatus,"TIMEOUT");
    Serial.printf("[DHT22 GPIO%u] %s | T brute=%.2f | H brute=%.2f | echecs=%u\n",
      PIN_DHT,dhtStatus,temperature,humidity,dhtFailures);
  }
}

void setupSecurityWatchdog() {
  // SECURITE: le timeout laisse une marge au loop non bloquant et déclenche un reset.
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t config = {};
  config.timeout_ms=8000;
  config.idle_core_mask=0;
  config.trigger_panic=true;
  esp_err_t result=esp_task_wdt_init(&config);
  if (result==ESP_ERR_INVALID_STATE)
    result=esp_task_wdt_reconfigure(&config);
#else
  esp_err_t result=esp_task_wdt_init(8,true);
#endif
  if (result!=ESP_OK) {
    Serial.printf("SECURITE: watchdog init impossible (%d)\n",result);
    return;
  }
  result=esp_task_wdt_add(NULL);
  if (result!=ESP_OK) {
    Serial.printf("SECURITE: abonnement watchdog impossible (%d)\n",result);
    return;
  }
  watchdogReady=true;
}

void sample(uint32_t now) {
  bool validTH=dhtHealthy(now);
  bool validCO2=isfinite(co2) && co2>=350 && co2<=5000;
  sensorsOK=validTH && validCO2;
  lastTemperature=indoorTemperature;
  lastHumidity=validTH ? externalHumidity : NAN;
  ++sequence;
  Serial.printf("\n--- Mesure a %lus ---\n", (unsigned long)(now/1000));
  Serial.printf("CO2 simule : %.0f ppm | Fenetre : %s | Clim : %s\n",
                co2, windowName(), acOn?"ON":"OFF");
  if (validTH) {
    Serial.printf("T interieure SIMULEE : %.1f C | DHT exterieur : %.1f C | humidite : %.0f %%\n",
                  indoorTemperature, outsideTemperature, externalHumidity);
    if (dhtFailures>0) Serial.printf("DHT : derniere mesure valide, age %.1f s ; nouvelle tentative en cours.\n",
                                     uint32_t(now-lastDhtSuccess)/1000.0);
  } else Serial.printf("DHT22 non disponible : %s. Verifier GPIO4, VCC et GND.\n", dhtStatus);


  if (!sensorsOK) {
    belowCount = 0;
    if (sessionActive) {
      sessionActive = false;
      Serial.printf("Essai suspendu : %s. Reprendre avec DEPART apres correction.\n",
                    validCO2 ? "DHT22 non disponible" : "CO2 hors plage");
    }
    return;
  }

  if (sessionActive) {
    if (!windowSwitch.active()) {
      sessionActive = false;
      belowCount = 0;
      event("essai_annule_fenetre_fermee");
    } else {
      belowCount = co2 <= TARGET_PPM ? min(int(belowCount) + 1, 3) : 0;
      if (!targetSent && belowCount >= 3) {
        targetSent = true;
        event("cible_atteinte_3_mesures");
      }
      if (!analysisSent && regressionCount<32) {
        regressionT[regressionCount]=uint32_t(now-startedAt)/1000.0;
        regressionC[regressionCount++]=co2;
      }
      if (!analysisSent && uint32_t(now - startedAt) >= ANALYSIS_MS) {
        computeLocalEstimate();
        analysisSent = true;
        event("120_secondes_donnees_pretes_pour_python");
        // Estimation initiale figee ; la cible reste confirmee par les mesures.
      }
    }
  }

  if (acOn && !windowSwitch.active() && co2 > HIGH_PPM)
    event("conseil_aerer_clim_ne_renouvelle_pas_air");
}

void setup() {
  Serial.begin(115200);
  setupSecurityWatchdog();
  dht.begin();
  pinMode(PIN_DHT, INPUT_PULLUP);
  lastDhtAttempt=millis(); // premier essai apres 2,5 s, sans bloquer
  Wire.begin(21,22);
  lcd.init(); lcd.backlight();
  pageButton.begin(); roomButton.begin();
  actualOccupants=pendingOccupants=int(analogRead(PIN_OCCUPANTS)*70L/4095L);
  pinMode(PIN_GREEN,OUTPUT); pinMode(PIN_AMBER,OUTPUT); pinMode(PIN_RED,OUTPUT);
  pinMode(PIN_GROUP,INPUT); pinMode(PIN_OCCUPANTS,INPUT);
  startButton.begin(); windowSwitch.begin(); wideSwitch.begin(); acButton.begin();
  pinMode(PIN_AC_LED, OUTPUT);
  digitalWrite(PIN_AC_LED, LOW);
  lastPhysics = lastSample = millis();
  event("demarrage_v1_autonome");
  screenLine(0,"ClasseAir+ V3");
  screenLine(1,"Simulation Wokwi");
  screenLine(2,"Mesure dans 5 s");
  screenLine(3,"PAGE: air/clim/salle");
}

void loop() {
  uint32_t now = millis();
  // Integrer le temps ecoule avec les ANCIENS etats, puis appliquer les entrees.
  evolveCO2(now);
  // Stabiliser le reglage PRESENCE avant application.
  int requestedOccupants=int(analogRead(PIN_OCCUPANTS)*70L/4095L);
  if (requestedOccupants!=pendingOccupants) {
    pendingOccupants=requestedOccupants; occupantsChangedAt=now;
  }
  if (pendingOccupants!=actualOccupants && uint32_t(now-occupantsChangedAt)>=150) {
    actualOccupants=pendingOccupants;
    if (sessionActive) {
      sessionActive=false; belowCount=0;
      Serial.printf("Effectif modifie : essai annule. Appuyer DEPART.\n");
    }
  }
  if (roomButton.update(now) && roomButton.active()) {
    roomIndex=(roomIndex+1)%3;
    co2=INITIAL_PPM; indoorTemperature=27.0;
    sessionActive=analysisSent=targetSent=false; belowCount=0;
    localEstimateAvailable=false; conflictTracking=conflictSent=false;
    pageIndex=0;
    Serial.printf("Salle S%d : nouveau scenario, CO2=1500, T=27C.\n",roomIndex+1);
  }
  bool windowChanged = windowSwitch.update(now);
  bool wideChanged = wideSwitch.update(now);

  if (windowChanged || (wideChanged && windowSwitch.active())) {
    event("changement_fenetre");
    // Une modification de ventilation invalide la comparaison du meme essai.
    if (sessionActive) {
      sessionActive = false;
      belowCount = 0;
      event("essai_annule_ventilation_modifiee_redemarrer");
    }
  }
  if (pageButton.update(now) && pageButton.active()) {
    pageIndex=(pageIndex+1)%3;
  }
  if (acButton.update(now) && acButton.active()) {
    acOn = !acOn;
    digitalWrite(PIN_AC_LED, acOn ? HIGH : LOW);
    event(acOn ? "clim_on_manuel" : "clim_off_manuel");
  }
  if (startButton.update(now) && startButton.active()) startSession(now);

  bool conflict = acOn && windowSwitch.active();
  if (conflict && !conflictTracking) {
    conflictTracking = true; conflictSent = false; conflictSince = now;
  }
  if (!conflict) { conflictTracking = false; conflictSent = false; }
  if (conflictTracking && !conflictSent
      && uint32_t(now - conflictSince) >= ANALYSIS_MS) {
    conflictSent = true;
    event("conflit_clim_fenetre_depuis_120s");
    // Conseil uniquement : ne pas annuler la commande manuelle.
  }
  readDht(millis());
  now=millis();
  sensorsOK=dhtHealthy(now) && isfinite(co2) && co2>=350 && co2<=5000;
  if (uint32_t(now - lastSample) >= SAMPLE_MS) {
    lastSample = now;
    sample(now);
  }
  if (uint32_t(now-lastScreen)>=500) {
    lastScreen=now;
    refreshScreen(now);
  }
  delay(1); // laisse le processeur disponible ; aucun delai bloquant de 120 s
  if (watchdogReady) {
    esp_err_t result=esp_task_wdt_reset();
    if (result!=ESP_OK)
      Serial.printf("SECURITE: alimentation watchdog en echec (%d)\n",result);
  }
}

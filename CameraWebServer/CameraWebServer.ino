#include "esp_camera.h"
#include <WiFi.h>

// ===========================
// CONFIGURACIÓN WIFI
// ===========================
const char* ssid = "brian";
const char* password = "brian123";

// ===========================
// PINES CAMARA AI-THINKER
// ===========================
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27

#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

// ===========================
// FUNCIONES
// ===========================
void startCameraServer();

void setup() {
  Serial.begin(115200);
  Serial.setDebugOutput(true);
  Serial.println();
  Serial.println("=========================");
  Serial.println("ESP32-CAM Iniciando...");
  Serial.println("=========================");

  // Configuración de la cámara
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  
  // Configuración según PSRAM
  if(psramFound()){
    Serial.println("PSRAM encontrado!");
    config.frame_size = FRAMESIZE_UXGA;  // 1600x1200
    config.jpeg_quality = 10;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;
  } else {
    Serial.println("PSRAM no encontrado, usando DRAM");
    config.frame_size = FRAMESIZE_SVGA;  // 800x600
    config.jpeg_quality = 12;
    config.fb_count = 1;
  }

  // Inicializar cámara
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Error al iniciar camara: 0x%x\n", err);
    return;
  }
  Serial.println("Camara inicializada correctamente");

  // Configuración del sensor
  sensor_t * s = esp_camera_sensor_get();
  
  // Ajustes para mejor calidad de imagen
  s->set_brightness(s, 0);     // -2 a 2
  s->set_contrast(s, 0);       // -2 a 2
  s->set_saturation(s, 0);     // -2 a 2
  s->set_special_effect(s, 0); // 0 a 6 (0 = Sin efecto)
  s->set_whitebal(s, 1);       // Balance de blancos automático
  s->set_awb_gain(s, 1);       // Ganancia AWB automática
  s->set_wb_mode(s, 0);        // Modo balance blancos
  s->set_exposure_ctrl(s, 1);  // Control exposición automático
  s->set_aec2(s, 0);           // AEC DSP
  s->set_ae_level(s, 0);       // Nivel AE (-2 a 2)
  s->set_aec_value(s, 300);    // Valor AEC (0 a 1200)
  s->set_gain_ctrl(s, 1);      // Control ganancia automático
  s->set_agc_gain(s, 0);       // Ganancia AGC (0 a 30)
  s->set_gainceiling(s, (gainceiling_t)0); // Techo ganancia
  s->set_bpc(s, 0);            // BPC
  s->set_wpc(s, 1);            // WPC
  s->set_raw_gma(s, 1);        // GMA
  s->set_lenc(s, 1);           // Corrección lente
  s->set_hmirror(s, 0);        // Espejo horizontal
  s->set_vflip(s, 0);          // Voltear vertical
  s->set_dcw(s, 1);            // DCW (ventana recorte)
  s->set_colorbar(s, 0);       // Barra de colores (0 = Off)
  
  // Reducir tamaño de frame para mejor FPS inicial
  s->set_framesize(s, FRAMESIZE_VGA);  // 640x480

  // Conectar WiFi
  WiFi.begin(ssid, password);
  WiFi.setSleep(false);

  Serial.print("Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("");
  Serial.println("WiFi conectado!");
  
  // Mostrar información de conexión
  Serial.println("=========================");
  Serial.println("INFORMACION DE CONEXION:");
  Serial.print("IP Local: ");
  Serial.println(WiFi.localIP());
  Serial.print("URL Camara: http://");
  Serial.println(WiFi.localIP());
  Serial.println("=========================");
  Serial.println("\nEndpoints disponibles:");
  Serial.print("  • http://");
  Serial.print(WiFi.localIP());
  Serial.println("/");
  Serial.print("  • http://");
  Serial.print(WiFi.localIP());
  Serial.println("/cam-hi.jpg");
  Serial.print("  • http://");
  Serial.print(WiFi.localIP());
  Serial.println("/cam-lo.jpg");
  Serial.print("  • http://");
  Serial.print(WiFi.localIP());
  Serial.println(":81/stream");
  Serial.println("=========================\n");

  // Iniciar servidor de cámara
  startCameraServer();

  Serial.println("Servidor de camara iniciado!");
  Serial.println("¡ESP32-CAM listo para usar!");
}

void loop() {
  // El servidor web maneja todo en segundo plano
  delay(10000);
}
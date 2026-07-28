import os

ktr_template = """<?xml version="1.0" encoding="UTF-8"?>
<transformation>
  <info>
    <name>ETL_Silver_Maestro</name>
    <description>Integracion de 3 anos de ENEMDU</description>
    <directory>/</directory>
    <connection>
      <name>postgres_dw</name>
      <server>localhost</server>
      <type>POSTGRESQL</type>
      <access>Native</access>
      <database>enemdu_dw</database>
      <port>5432</port>
      <username>postgres</username>
      <password>admin</password>
    </connection>
    <connection>
      <name>postgres_raw</name>
      <server>localhost</server>
      <type>POSTGRESQL</type>
      <access>Native</access>
      <database>enemdu_raw</database>
      <port>5432</port>
      <username>postgres</username>
      <password>admin</password>
    </connection>
  </info>

  <order>
    <hop> <from>Excel Personas 2024</from> <to>Unificar Personas</to> <enabled>Y</enabled> </hop>
    <hop> <from>CSV Personas 2025</from> <to>Unificar Personas</to> <enabled>Y</enabled> </hop>
    <hop> <from>DB Personas 2026</from> <to>Unificar Personas</to> <enabled>Y</enabled> </hop>
    
    <hop> <from>Excel Viviendas 2024</from> <to>Unificar Viviendas</to> <enabled>Y</enabled> </hop>
    <hop> <from>CSV Viviendas 2025</from> <to>Unificar Viviendas</to> <enabled>Y</enabled> </hop>
    <hop> <from>DB Viviendas 2026</from> <to>Unificar Viviendas</to> <enabled>Y</enabled> </hop>

    <hop> <from>Unificar Personas</from> <to>Filter Jefes (p04=1)</to> <enabled>Y</enabled> </hop>
    <hop> <from>Filter Jefes (p04=1)</from> <to>Limpiar Nulos Ingresos</to> <enabled>Y</enabled> </hop>
    <hop> <from>Limpiar Nulos Ingresos</from> <to>Sort Jefes</to> <enabled>Y</enabled> </hop>
    
    <hop> <from>Unificar Viviendas</from> <to>Sort Viviendas</to> <enabled>Y</enabled> </hop>
    
    <hop> <from>Sort Jefes</from> <to>Merge Join</to> <enabled>Y</enabled> </hop>
    <hop> <from>Sort Viviendas</from> <to>Merge Join</to> <enabled>Y</enabled> </hop>
    
    <hop> <from>Merge Join</from> <to>Output PostgreSQL Silver</to> <enabled>Y</enabled> </hop>
  </order>

  <!-- ================= PERSONAS ================= -->
  <step>
    <name>Excel Personas 2024</name>
    <type>ExcelInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <file>
      <name>${Internal.Entry.Current.Directory}/fuentes/BDDenemdu_personas_2024_anual.xlsx</name>
    </file>
    <fields>
      <field><name>id_hogar</name><type>String</type></field>
      <field><name>p04</name><type>Integer</type></field>
      <field><name>ingrl</name><type>Number</type></field>
    </fields>
    <GUI><xloc>100</xloc><yloc>100</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>CSV Personas 2025</name>
    <type>CsvInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <filename>${Internal.Entry.Current.Directory}/fuentes/BDDenemdu_personas_2025_anual.csv</filename>
    <separator>;</separator><enclosure>"</enclosure><header>Y</header>
    <fields>
      <field><name>id_hogar</name><type>String</type></field>
      <field><name>p04</name><type>Integer</type></field>
      <field><name>ingrl</name><type>Number</type></field>
    </fields>
    <GUI><xloc>100</xloc><yloc>200</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>DB Personas 2026</name>
    <type>TableInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <connection>postgres_raw</connection>
    <sql>SELECT CAST(id_hogar AS VARCHAR) as id_hogar, p04, ingrl FROM raw_persona_2026</sql>
    <GUI><xloc>100</xloc><yloc>300</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Unificar Personas</name>
    <type>Dummy</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <GUI><xloc>250</xloc><yloc>200</yloc><draw>Y</draw></GUI>
  </step>

  <!-- ================= VIVIENDAS ================= -->
  <step>
    <name>Excel Viviendas 2024</name>
    <type>ExcelInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <file>
      <name>${Internal.Entry.Current.Directory}/fuentes/BDDenemdu_vivienda_2024_anual.xlsx</name>
    </file>
    <fields>
      <field><name>id_hogar</name><type>String</type></field>
    </fields>
    <GUI><xloc>100</xloc><yloc>400</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>CSV Viviendas 2025</name>
    <type>CsvInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <filename>${Internal.Entry.Current.Directory}/fuentes/BDDenemdu_vivienda_2025_anual.csv</filename>
    <separator>;</separator><enclosure>"</enclosure><header>Y</header>
    <fields>
      <field><name>id_hogar</name><type>String</type></field>
    </fields>
    <GUI><xloc>100</xloc><yloc>500</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>DB Viviendas 2026</name>
    <type>TableInput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <connection>postgres_raw</connection>
    <sql>SELECT CAST(id_hogar AS VARCHAR) as id_hogar FROM raw_vivienda_hogar_2026</sql>
    <GUI><xloc>100</xloc><yloc>600</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Unificar Viviendas</name>
    <type>Dummy</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <GUI><xloc>250</xloc><yloc>500</yloc><draw>Y</draw></GUI>
  </step>

  <!-- ================= TRANSFORMACIONES ================= -->
  <step>
    <name>Filter Jefes (p04=1)</name>
    <type>FilterRows</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <send_true_to>Limpiar Nulos Ingresos</send_true_to>
    <compare>
      <condition>
        <leftvalue>p04</leftvalue><function>=</function><value><name>constant</name><type>Integer</type><text>1</text><length>-1</length><precision>0</precision><isnull>N</isnull></value>
      </condition>
    </compare>
    <GUI><xloc>350</xloc><yloc>200</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Limpiar Nulos Ingresos</name>
    <type>IfNull</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <replaceAllByValue/>
    <replaceAllMask/>
    <selectFields>Y</selectFields>
    <selectValuesType>N</selectValuesType>
    <setEmptyStringAll>N</setEmptyStringAll>
    <valuetypes/>
    <fields>
      <field><name>ingrl</name><value>0</value></field>
    </fields>
    <GUI><xloc>450</xloc><yloc>200</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Sort Jefes</name>
    <type>SortRows</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <sort_size>1000000</sort_size>
    <fields>
      <field><name>id_hogar</name><ascending>Y</ascending></field>
    </fields>
    <GUI><xloc>550</xloc><yloc>200</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Sort Viviendas</name>
    <type>SortRows</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <sort_size>1000000</sort_size>
    <fields>
      <field><name>id_hogar</name><ascending>Y</ascending></field>
    </fields>
    <GUI><xloc>550</xloc><yloc>500</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Merge Join</name>
    <type>MergeJoin</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <join_type>LEFT OUTER</join_type>
    <step1>Sort Viviendas</step1>
    <step2>Sort Jefes</step2>
    <keys_1><key>id_hogar</key></keys_1>
    <keys_2><key>id_hogar</key></keys_2>
    <GUI><xloc>650</xloc><yloc>350</yloc><draw>Y</draw></GUI>
  </step>

  <step>
    <name>Output PostgreSQL Silver</name>
    <type>TableOutput</type>
    <copies>1</copies>
    <distribute>Y</distribute>
    <partitioning><method>none</method></partitioning>
    <connection>postgres_dw</connection>
    <table>enemdu_silver_consolidado</table>
    <commit>1000</commit>
    <truncate>Y</truncate>
    <GUI><xloc>800</xloc><yloc>350</yloc><draw>Y</draw></GUI>
  </step>

</transformation>
"""

with open("etl_silver_maestro.ktr", "w") as f:
    f.write(ktr_template)

print("KTR Maestro generado correctamente.")

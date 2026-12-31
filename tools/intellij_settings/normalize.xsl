<?xml version="1.0" encoding="UTF-8"?>
<!-- Normalizes IntelliJ XML for `chezmoi diff`: indentation, attribute ordering and name/key ordering. -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="xml" indent="yes" encoding="UTF-8"/>
  <xsl:strip-space elements="*"/>

  <xsl:template match="@*|node()">
    <xsl:copy>
      <xsl:apply-templates select="@*">
        <xsl:sort select="name()"/>
      </xsl:apply-templates>
      <xsl:apply-templates select="node()">
        <xsl:sort select="@name"/>
        <xsl:sort select="@key"/>
      </xsl:apply-templates>
    </xsl:copy>
  </xsl:template>

  <!-- Element order is significant inside these containers. -->
  <xsl:template match="list|array">
    <xsl:copy>
      <xsl:apply-templates select="@*">
        <xsl:sort select="name()"/>
      </xsl:apply-templates>
      <xsl:apply-templates select="node()"/>
    </xsl:copy>
  </xsl:template>
</xsl:stylesheet>

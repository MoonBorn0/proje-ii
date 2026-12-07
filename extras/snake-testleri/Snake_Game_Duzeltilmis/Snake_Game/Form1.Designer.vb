<Global.Microsoft.VisualBasic.CompilerServices.DesignerGenerated()> _
Partial Class Form1
    Inherits System.Windows.Forms.Form

    <System.Diagnostics.DebuggerNonUserCode()> _
    Protected Overrides Sub Dispose(ByVal disposing As Boolean)
        Try
            If disposing AndAlso components IsNot Nothing Then
                components.Dispose()
            End If
        Finally
            MyBase.Dispose(disposing)
        End Try
    End Sub

    Private components As System.ComponentModel.IContainer

    <System.Diagnostics.DebuggerStepThrough()> _
    Private Sub InitializeComponent()
        Me.components = New System.ComponentModel.Container()
        Me.pb_Field = New System.Windows.Forms.PictureBox()
        Me.tm_SnakeMover = New System.Windows.Forms.Timer(Me.components)
        CType(Me.pb_Field, System.ComponentModel.ISupportInitialize).BeginInit()
        Me.SuspendLayout()
        '
        'pb_Field (TC-03 Düzeltmesi: Visible = True ve koyu arka plan rengi)
        '
        Me.pb_Field.BackColor = System.Drawing.Color.FromArgb(25, 35, 50)
        Me.pb_Field.BorderStyle = System.Windows.Forms.BorderStyle.FixedSingle
        Me.pb_Field.Location = New System.Drawing.Point(12, 16)
        Me.pb_Field.Name = "pb_Field"
        Me.pb_Field.Size = New System.Drawing.Size(620, 454)
        Me.pb_Field.TabIndex = 0
        Me.pb_Field.TabStop = False
        Me.pb_Field.Visible = True
        '
        'tm_SnakeMover (TC-04 Düzeltmesi: Başlangıçta Enabled = False, yön tuşuyla başlar)
        '
        Me.tm_SnakeMover.Enabled = False
        Me.tm_SnakeMover.Interval = 50
        '
        'Form1
        '
        Me.AutoScaleDimensions = New System.Drawing.SizeF(6.0!, 13.0!)
        Me.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font
        Me.BackColor = System.Drawing.SystemColors.GradientActiveCaption
        Me.ClientSize = New System.Drawing.Size(644, 482)
        Me.Controls.Add(Me.pb_Field)
        Me.KeyPreview = True
        Me.Name = "Form1"
        Me.Text = "Snake Game - Skor: 0"
        CType(Me.pb_Field, System.ComponentModel.ISupportInitialize).EndInit()
        Me.ResumeLayout(False)

    End Sub
    Friend WithEvents pb_Field As System.Windows.Forms.PictureBox
    Friend WithEvents tm_SnakeMover As System.Windows.Forms.Timer

End Class

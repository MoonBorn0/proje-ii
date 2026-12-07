Public Class Form1

#Region "Snake Staff"
    Dim snake(1000) As PictureBox
    Dim lenght_of_Snake As Integer = -1
    Dim left_right_mover As Integer = 0
    Dim up_down_mover As Integer = 0
    Dim score As Integer = 0
    Dim r As New Random
    Dim Mouse As New PictureBox

    Private Sub create_head()
        lenght_of_Snake += 1
        snake(lenght_of_Snake) = New PictureBox
        With snake(lenght_of_Snake)
            .Height = 10
            .Width = 10
            .BackColor = Color.LimeGreen
            .Top = ((pb_Field.Top + pb_Field.Bottom) \ 20) * 10
            .Left = ((pb_Field.Left + pb_Field.Right) \ 20) * 10
        End With
        Me.Controls.Add(snake(lenght_of_Snake))
        snake(lenght_of_Snake).BringToFront()
        lenght_Snake()
    End Sub

    Private Sub lenght_Snake()
        lenght_of_Snake += 1
        snake(lenght_of_Snake) = New PictureBox
        With snake(lenght_of_Snake)
            .Height = 10
            .Width = 10
            .BackColor = Color.White
            ' TC-04 Düzeltmesi: İlk kuyruk parçasını başın soluna yerleştirerek başlangıç çakışmasını önle
            If lenght_of_Snake = 1 Then
                .Top = snake(0).Top
                .Left = snake(0).Left - 10
            Else
                .Top = snake(lenght_of_Snake - 1).Top
                .Left = snake(lenght_of_Snake - 1).Left
            End If
        End With
        ' TC-03 Düzeltmesi: snake(lenght_of_Snake - 1) yerine yeni oluşturulan snake(lenght_of_Snake) eklendi
        Me.Controls.Add(snake(lenght_of_Snake))
        snake(lenght_of_Snake).BringToFront()
    End Sub

    Private Sub Reset_Game()
        tm_SnakeMover.Stop()
        For i As Integer = 0 To lenght_of_Snake
            If snake(i) IsNot Nothing Then
                Me.Controls.Remove(snake(i))
                snake(i).Dispose()
                snake(i) = Nothing
            End If
        Next
        lenght_of_Snake = -1
        left_right_mover = 0
        up_down_mover = 0
        score = 0
        Me.Text = "Snake Game - Skor: 0"
        create_head()
        Mouse.Left = r.Next(pb_Field.Left + 10, pb_Field.Right - 20)
        Mouse.Top = r.Next(pb_Field.Top + 10, pb_Field.Bottom - 20)
        Mouse.BringToFront()
    End Sub

    ' TC-04 & TC-05 Düzeltmesi: Büyük/küçük harf (W,A,S,D) + Yön Tuşları + 180 derece ters yön koruması
    Private Sub Form1_KeyDown(ByVal sender As Object, ByVal e As System.Windows.Forms.KeyEventArgs) Handles Me.KeyDown
        Dim moved As Boolean = False
        Select Case e.KeyCode
            Case Keys.A, Keys.Left
                If left_right_mover <> 10 Then
                    left_right_mover = -10
                    up_down_mover = 0
                    moved = True
                End If
            Case Keys.D, Keys.Right
                If left_right_mover <> -10 Then
                    left_right_mover = 10
                    up_down_mover = 0
                    moved = True
                End If
            Case Keys.W, Keys.Up
                If up_down_mover <> 10 Then
                    left_right_mover = 0
                    up_down_mover = -10
                    moved = True
                End If
            Case Keys.S, Keys.Down
                If up_down_mover <> -10 Then
                    left_right_mover = 0
                    up_down_mover = 10
                    moved = True
                End If
        End Select

        If moved AndAlso Not tm_SnakeMover.Enabled Then
            tm_SnakeMover.Start()
        End If
    End Sub

    Private Sub tm_SnakeMover_Tick(ByVal sender As System.Object, ByVal e As System.EventArgs) Handles tm_SnakeMover.Tick
        If left_right_mover = 0 AndAlso up_down_mover = 0 Then Exit Sub

        For i = lenght_of_Snake To 1 Step -1
            snake(i).Top = snake(i - 1).Top
            snake(i).Left = snake(i - 1).Left
        Next

        snake(0).Top += up_down_mover
        snake(0).Left += left_right_mover
        collide_With_walls()
        collide_with_mouse()
        collide_with_itself()
    End Sub
#End Region

    Private Sub Form1_Load(ByVal sender As System.Object, ByVal e As System.EventArgs) Handles MyBase.Load
        create_head()
        Create_mouse()
    End Sub

#Region "Collation"
    Private Sub collide_With_walls()
        If snake(0).Left < pb_Field.Left OrElse
           snake(0).Right > pb_Field.Right OrElse
           snake(0).Top < pb_Field.Top OrElse
           snake(0).Bottom > pb_Field.Bottom Then
            tm_SnakeMover.Stop()
            MsgBox("You Lost! Skorunuz: " & score, MsgBoxStyle.Information, "Oyun Bitti")
            Reset_Game()
        End If
    End Sub

    Private Sub collide_with_mouse()
        If snake(0).Bounds.IntersectsWith(Mouse.Bounds) Then
            lenght_Snake()
            score += 10
            Me.Text = "Snake Game - Skor: " & score
            Mouse.Left = r.Next(pb_Field.Left + 10, pb_Field.Right - 20)
            Mouse.Top = r.Next(pb_Field.Top + 10, pb_Field.Bottom - 20)
            Mouse.BringToFront()
        End If
    End Sub

    Private Sub collide_with_itself()
        For i = 1 To lenght_of_Snake
            If snake(0).Bounds.IntersectsWith(snake(i).Bounds) Then
                tm_SnakeMover.Stop()
                MsgBox("You Lost! Kendi kuyruğunuza çarptınız. Skorunuz: " & score, MsgBoxStyle.Information, "Oyun Bitti")
                Reset_Game()
                Exit For
            End If
        Next
    End Sub
#End Region

#Region "Mouse Staff"
    Private Sub Create_mouse()
        With Mouse
            .Width = 10
            .Height = 10
            .BackColor = Color.Red
            .Left = r.Next(pb_Field.Left + 10, pb_Field.Right - 20)
            .Top = r.Next(pb_Field.Top + 10, pb_Field.Bottom - 20)
        End With
        Me.Controls.Add(Mouse)
        Mouse.BringToFront()
    End Sub
#End Region

    Private Sub pb_Field_Click(ByVal sender As System.Object, ByVal e As System.EventArgs) Handles pb_Field.Click

    End Sub
End Class

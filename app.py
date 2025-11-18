import csv
from sklearn.preprocessing import LabelEncoder
from flask import Flask, render_template, request, redirect, url_for, flash
import numpy as np
import mysql.connector
import cv2, os
import pandas as pd
from PIL import Image
import datetime
import time
import math
import pickle
import requests
import calendar
import time
from datetime import datetime
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'attendance system'
mydb = mysql.connector.connect(host="localhost", user="root", passwd="", port= 3306, database="smart_attendance")
cursor = mydb.cursor()


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/adminhome')
def adminhome():
    return render_template('adminhome.html')

@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        email = request.form['uname']
        password = request.form['password']
        if email == 'admin' and password == 'admin':
            flash("Welcome Admin", "success")
            return render_template('adminhome.html')
        else:
            flash("Invalid Credentials Please Try Again", "warning")
            return render_template('admin.html')
    return render_template('admin.html')


@app.route("/addback", methods=['POST', 'GET'])
def addback():
    if request.method == 'POST':
        Id = request.form['rno']
        name = request.form['name']
        pno = request.form['pno']
        cam = cv2.VideoCapture(0)
        harcascadePath = "Haarcascade/haarcascade_frontalface_default.xml"
        detector = cv2.CascadeClassifier(harcascadePath)
        sampleNum = 0
        df = pd.read_csv("Student_Details/StudentDetails.csv")
        val = df.Roll_Number.values
        if Id in str(val):
            flash("Roll already exists", "danger")
            return render_template("updatedata.html")

        else:
            while (True):
                ret, img = cam.read()
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = detector.detectMultiScale(gray, 1.3, 5)
                for (x, y, w, h) in faces:
                    cv2.rectangle(img, (x, y), (x + w, y + h), (255, 0, 0), 2)
                    # incrementing sample number
                    sampleNum = sampleNum + 1
                    # saving the captured face in the dataset folder TrainingImage
                    cv2.imwrite("TrainingImage/ " + name + "." + Id + '.' + str(
                        sampleNum) + ".jpg", gray[y:y + h, x:x + w])
                    # display the frame

                else:
                    cv2.imshow('frame', img)
                    # wait for 100 miliseconds
                if cv2.waitKey(100) & 0xFF == ord('q'):
                    break
                    # break if the sample number is morethan 100
                elif sampleNum > 250:
                    break
        cam.release()
        cv2.destroyAllWindows()
        # res = "Roll Number : " + Id + " Name : " + name
        row = [Id, name, pno]
        with open('Student_Details/StudentDetails.csv', 'a+') as csvFile:
            writer = csv.writer(csvFile)
            writer.writerow(row)
        csvFile.close()
        flash("Captured images successfully!!", "success")
        return render_template("updatedata.html")
        
    return render_template("updatedata.html")


@app.route('/trainback')
def trainback():
    le = LabelEncoder()
    faces, Id = getImagesAndLabels("TrainingImage")
    Id = le.fit_transform(Id)
    output = open('label_encoder.pkl', 'wb')
    pickle.dump(le, output)
    output.close()
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(faces, np.array(Id))
    recognizer.save(r"Trained_Model\Trainner.yml")

    flash("Model Trained Successfully", "success")
    return render_template('adminhome.html')


def getImagesAndLabels(path):
    imagePaths = [os.path.join(path, f) for f in os.listdir(path)]
    faces = []
    Ids = []
    for imagePath in imagePaths:
        if imagePath==r"TrainingImage\Thumbs.db":
            continue
        pilImage = Image.open(imagePath).convert('L')
        imageNp = np.array(pilImage, 'uint8')
        Id = str(os.path.split(imagePath)[-1].split(".")[1])
        faces.append(imageNp)
        Ids.append(Id)
    return faces, Ids


@app.route('/view_students')
def view_students():
    df = pd.read_csv('Student_Details/StudentDetails.csv')

    return render_template('view_students.html', col_name=df.columns, row_val=list(df.values.tolist()))


@app.route('/admin')
def admin():
    return render_template('admin.html')


def findDay(date):
    day, m1, year = (int(i) for i in date.split('-'))
    dayNumber = calendar.weekday(year, m1, day)
    days = ["Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"]
    return (days[dayNumber])


@app.route('/viewreport', methods=['POST', 'GET'])
def viewreport():
    if request.method == "POST":
        opt = request.form.get('opt')
        rno = request.form.get('rno')

        # Using parameterized queries to prevent SQL injection
        if opt == "day":
            sql = "SELECT * FROM attendance WHERE date1 = %s"
            msg = 'Day Attendance Report'
        else:
            sql = "SELECT * FROM attendance WHERE m1 = %s"
            msg = 'Month Attendance Report'
        
        cursor.execute(sql, (rno,))  # Execute the query with rno as a parameter
        data = cursor.fetchall()

        # If data exists for the given input, render viewstudentreport.html; else, view_reports.html
        if data:
            return render_template('viewstudentreport.html', data=data, msg=msg, a=rno)
        else:
            return render_template('view_reports.html', msg="No data found for the given input.", a=rno)

    # GET request or initial page load without POST data
    return render_template('view_reports.html')


@app.route('/prediction')
def prediction():
    recognizer = cv2.face.LBPHFaceRecognizer_create()  # cv2.createLBPHFaceRecognizer()
    recognizer.read(r"Trained_Model\Trainner.yml")
    harcascadePath = r"Haarcascade\haarcascade_frontalface_default.xml"
    faceCascade = cv2.CascadeClassifier(harcascadePath);
    # df = pd.read_csv(r"Student_Details\StudentDetails.csv")
    cam = cv2.VideoCapture(0)
    # print(df)
    font = cv2.FONT_HERSHEY_SIMPLEX
    pkl_file = open('label_encoder.pkl', 'rb')
    le = pickle.load(pkl_file)
    pkl_file.close()
    data = pd.read_csv("Student_Details/StudentDetails.csv")
    # print(data)
    # rollno=data['Id']
    val = str(data.Roll_Number.values)


    det = 0
    while True:
        ret, im = cam.read()
        gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        faces = faceCascade.detectMultiScale(gray, 1.2, 5)
        for (x, y, w, h) in faces:
            cv2.rectangle(im, (x, y), (x + w, y + h), (225, 0, 0), 2)
            Id, conf = recognizer.predict(gray[y:y + h, x:x + w])
            
            print(Id,conf)
            if conf > 48:
                s_name = "Unknown"
            else:
                det += 1
                tt = le.inverse_transform([Id])
                # print(type(tt))
                tt = tt[0]
                r1 = int(tt)
                # print(r1)
                rno = str(tt)
                mobile_number = data[data['Roll_Number'] == r1]
                mobile_number = mobile_number['MobileNumber']
                stu_name = data[data['Roll_Number'] == r1]
                stu_name = stu_name['Name']
                s_name = list(stu_name)
                s_name = s_name[0]
                # print('Mobile Number:',mobile_number)
                # # print(rno)
                b = list(mobile_number)
                # print(b)
                bb = b[0]
                student_name = data[data['Roll_Number'] == r1]
                student_name = student_name['Name']
                a = list(student_name)
                aa = a[0]

                if det == 50:
                    ts = time.time()
                    # date = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d')
                    timeStamp = datetime.fromtimestamp(ts).strftime('%H:%M:%S')
                    in_time = int(timeStamp.split(':')[0]) * 60
                    # in_time=500
                    local = datetime.now()
                    date1 = datetime.now().strftime('%d-%m-%Y')
                    m1 = local.strftime("%B")
                    sql = "select count(*) from attendance where rno='%s' and date1='%s'" % (rno, date1)
                    z = pd.read_sql_query(sql, mydb)
                    count = z.values[0][0]
                    if 600 >= in_time:  # Befor 10
                        if count == 0:
                            status = 'Early Coming'
                            sql = "insert into attendance(rno,in_time,in_status,date1,m1) values(%s,%s,%s,%s,%s)"
                            val = (rno, timeStamp, status, date1, m1)
                            cursor.execute(sql, val)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = aa + " attended at on time " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))
                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)


                        else:
                            s = "Early Out"
                            sq = "update attendance set out_time='%s', out_status='%s' where rno='%s' and date1='%s' and m1='%s'" %(
                                timeStamp, s, rno, date1, m1)
                            cursor.execute(sq)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = str(aa) + " left Early at " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))

                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)
                    elif 600 < in_time and 720 >= in_time:  # after 10-12
                        print("ddddddddddd")
                        if count == 0:
                            status = 'Late Coming'
                            sql = "insert into attendance(rno,in_time,in_status,date1,m1) values(%s,%s,%s,%s,%s)"
                            val = (rno, timeStamp, status, date1, m1)
                            cursor.execute(sql, val)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = str(aa) + "attended Lately at " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))

                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)
                        else:
                            s = "Early Out"
                            sq = "update attendance set out_time='%s',out_status='%s' where rno='%s' and date1='%s'" % (
                                timeStamp, s, rno, date1)
                            cursor.execute(sq)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = str(aa) + "left early at " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))

                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)

                    elif 720 <= in_time and 960 >= in_time:  # 12-4
                        print("lllllllllllllllll")
                        # sql="select count(*) from attendance where rno='%s' and date1='%s'"%(rno,date)
                        # x=pd.read_sql_query(sql,mydb)
                        # count=x.values[0][0]
                        if count == 0:
                            print("kkkkkkkkkkkkkkk")
                            status = 'Afternoon Come'
                            sql = "insert into attendance(rno,in_time,in_status,date1,m1) values(%s,%s,%s,%s,%s)"
                            val = (rno, timeStamp, status, date1, m1)
                            cursor.execute(sql, val)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = str(aa) + " attended  Afternoon session at " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))

                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)
                        else:
                            print("uuuuuuuuuuuuuuuuuu")
                            s = "Early Out"
                            sq = "update attendance set out_time='%s',out_status='%s' where rno='%s' and date1='%s'" % (
                                timeStamp, s, rno, date1)
                            cursor.execute(sq)
                            mydb.commit()
                            url = "https://www.fast2sms.com/dev/bulkV2"

                            message = str(aa) + " left Early at " + timeStamp + "."
                            no = bb
                            print(no)
                            print(type(no))

                            data1 = {
                                "route": "q",
                                "message": message,
                                "language": "english",
                                "flash": 0,
                                "numbers": no,
                            }

                            headers = {
                                "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                                "Content-Type": "application/json"
                            }

                            response = requests.post(url, headers=headers, json=data1)
                            print(response)
                    else:  # after 4

                        print("aaaaaaaaaaaaaaaa")
                        s = "Perfect Out"
                        sq = "update attendance set out_time='%s',out_status='%s' where rno='%s' and date1='%s'" % (
                            timeStamp, s, rno, date1)
                        cursor.execute(sq)
                        mydb.commit()
                        url = "https://www.fast2sms.com/dev/bulkV2"
                        message = str(aa) + " fulfield hours and left at " + timeStamp + "."
                        no = bb
                        print(no)
                        print(type(no))

                        data1 = {
                            "route": "q",
                            "message": message,
                            "language": "english",
                            "flash": 0,
                            "numbers": no,
                        }

                        headers = {
                            "authorization": "SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI",
                            "Content-Type": "application/json"
                        }

                        response = requests.post(url, headers=headers, json=data1)
                        print(response)
                    det = 0

            if (conf > 55):
                noOfFile = len(os.listdir("ImageUnknown")) + 1
                cv2.imwrite(r"ImageUnknown\Image" + str(noOfFile) + ".jpg", im[y:y + h, x:x + w])
            cv2.putText(im, str(s_name), (x, y + h), font, 1, (255, 255, 255), 2)
        cv2.imshow('im', im)
        if (cv2.waitKey(1) == ord('q')):
            break
    cam.release()
    cv2.destroyAllWindows()
    flash("Attendance taken", "success")
    return render_template('index.html')


@app.route('/viewdata', methods=['POST', 'GET'])
def viewdata():
    # Default logic or value for 'rno' if not a POST request
    rno = None

    if request.method == 'POST':
        rno = request.form['rno']
    
    # Check if 'rno' was provided and set
    if rno:
        # Parameterized query for safety
        sql = "SELECT * FROM attendance WHERE rno=%s"
        cursor.execute(sql, (rno,))  # 'rno' is passed as a tuple
        data = cursor.fetchall()
        
        # Decide which template to render based on whether data was found
        if data:  # If data for 'rno' exists
            return render_template('viewalldata.html', data=data)
        else:  # No data found for 'rno'
            return render_template('viewdata.html', data=data)
    else:
        # If 'rno' is not set, either render a default page or prompt for input
        return render_template('viewdata.html') 
    # if request.method == 'POST':
    #     rno = request.form['rno']
    # sql = "select * from attendance where rno='%s'"%(rno)
    # cursor.execute(sql, mydb)
    # data = cursor.fetchall()
    # return render_template('viewalldata.html', data=data)










@app.route("/marksback", methods=['POST', 'GET'])
def marksback():
    if request.method == 'POST':
        rno = request.form['rno']
        name = request.form['name']
        pno = request.form['pno']
        mid = request.form['mid']
        # sub=request.form['sub']
        # mrk = request.form['mrk']
        # marks1 = request.form['marks']
        sem = request.form['sem']
        year = request.form['year']
        dic = request.form
        print(dic)
        data = {}
        m={}
        for key, value in dic.to_dict().items():
            if "member" in key:
                data[key] = value
            if "merks" in key:
                m[key]=value
        # print(data)
        # print(m)
        subjects = [(k, data[k]) for k in data]
        marks = [(k, m[k]) for k in m]
        x = [i[1] for i in subjects]
        # print(x)
        y = [i[1] for i in marks]
        # print(y)
        date1 = datetime.now().strftime('%d-%m-%Y')
        mcomp = year + sem + mid
        print(mcomp)
        df = pd.read_csv("Student_Details/StudentDetails.csv")
        val = df.Roll_Number.values
        if rno in str(val):
            print("not available")
            flash("Roll not available", "danger")
            return render_template("admin.html")
        else:
            ss = "select count(*) from mid_results where rno='" + rno + "' and mcomp='" + mcomp + "'"
            z = pd.read_sql_query(ss, mydb)
            count = z.values[0][0]
            sub = []
            print("Count====", count)
            if count == 0:
                for i in range(len(x)):
                    sub_lists = str(x[i])
                    mrk_lists = str(y[i])
                    # print(marks)
                    total_data=sub_lists+':'+mrk_lists
                    sq = "insert into mid_results(sname,rno,pno,year,sem,section,subject,marks,d1,mcomp)values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                    val = (name, rno, pno, year, sem, mid, sub_lists, mrk_lists, date1, mcomp)
                    cursor.execute(sq, val)
                    mydb.commit()
                    print(sq)
                    print(val)
                    # url = "https://www.fast2sms.com/dev/bulkV2"
                    # message = 'Dear Parent' + '\n' + name + 'has secured below marks in ' + mid + ': ' + total_data
                    # no = pno
                    # print(no)
                    # print(type(no))

                    # data1 = {
                    #     "route": "q",
                    #     "message": message,
                    #     "language": "english",
                    #     "flash": 0,
                    #     "numbers": no,
                    # }

                    # headers = {
                    #     "authorization": "IST0gV8v69pFKzWeXDanQtPlboBAGwLk5hNRZcryOuiC7UjM2xQMzJgjplbUPXOeFDoyicSLZfIB61mT",
                    #     "Content-Type": "application/json"
                    # }

                    # response = requests.post(url, headers=headers, json=data1)
                    # print(response)

                flash("Data already submitted", "success")
                return render_template('addmarks.html')
    return render_template('addmarks.html')


if __name__ == '__main__':
    app.run(debug=True)

// shopping cart module
// written by dev intern, jan 2019
// DO NOT TOUCH - works on my machine

var ITEMS = []
var total = 0
var disc = 0
var usr = null
var logged = false

function addItem(n, p, q) {
    var found = false
    for (var i = 0; i < ITEMS.length; i++) {
        if (ITEMS[i].n == n) {
            ITEMS[i].q = ITEMS[i].q + q
            found = true
        }
    }
    if (found == false) {
        var obj = new Object()
        obj.n = n
        obj.p = p
        obj.q = q
        obj.tot = p * q
        ITEMS.push(obj)
    }
    calcTotal()
    updateUI()
}

function removeItem(n) {
    var newArr = []
    for (var i = 0; i < ITEMS.length; i++) {
        if (ITEMS[i].n != n) {
            newArr.push(ITEMS[i])
        }
    }
    ITEMS = newArr
    calcTotal()
    updateUI()
}

function calcTotal() {
    var t = 0
    for (var i = 0; i < ITEMS.length; i++) {
        t = t + (ITEMS[i].p * ITEMS[i].q)
    }
    // apply discount
    if (disc != 0) {
        if (disc == 10) {
            t = t - (t * 0.10)
        }
        if (disc == 20) {
            t = t - (t * 0.20)
        }
        if (disc == 30) {
            t = t - (t * 0.30)
        }
        if (disc == 50) {
            t = t - (t * 0.50)
        }
    }
    // tax
    t = t + (t * 0.21)
    total = t
}

function applyCode(code) {
    if (code == "SAVE10") {
        disc = 10
        calcTotal()
        updateUI()
        return true
    } else {
        if (code == "SAVE20") {
            disc = 20
            calcTotal()
            updateUI()
            return true
        } else {
            if (code == "HALFOFF") {
                disc = 50
                calcTotal()
                updateUI()
                return true
            } else {
                if (code == "VIP") {
                    if (logged == true) {
                        if (usr != null) {
                            if (usr.type == "vip") {
                                disc = 30
                                calcTotal()
                                updateUI()
                                return true
                            } else {
                                alert("VIP code only for VIP users")
                                return false
                            }
                        }
                    }
                }
            }
        }
    }
    alert("Invalid code")
    return false
}

function checkout() {
    if (ITEMS.length == 0) {
        alert("Cart is empty!")
        return
    }
    if (logged == false) {
        alert("Please login first")
        return
    }
    // send to server
    var xhr = new XMLHttpRequest()
    xhr.open("POST", "/api/checkout", true)
    xhr.setRequestHeader("Content-Type", "application/json")
    xhr.onreadystatechange = function() {
        if (xhr.readyState == 4) {
            if (xhr.status == 200) {
                var resp = JSON.parse(xhr.responseText)
                if (resp.ok == true) {
                    ITEMS = []
                    total = 0
                    disc = 0
                    updateUI()
                    alert("Order placed! ID: " + resp.orderId)
                } else {
                    alert("Error: " + resp.msg)
                }
            } else {
                alert("Server error, try again")
            }
        }
    }
    xhr.send(JSON.stringify({
        items: ITEMS,
        total: total,
        discount: disc,
        user: usr.id
    }))
}

function getItem(n) {
    for (var i = 0; i < ITEMS.length; i++) {
        if (ITEMS[i].n == n) {
            return ITEMS[i]
        }
    }
    return null
}

function updateQty(n, q) {
    if (q <= 0) {
        removeItem(n)
        return
    }
    for (var i = 0; i < ITEMS.length; i++) {
        if (ITEMS[i].n == n) {
            ITEMS[i].q = q
            ITEMS[i].tot = ITEMS[i].p * q
        }
    }
    calcTotal()
    updateUI()
}

function clearCart() {
    ITEMS = []
    total = 0
    disc = 0
    updateUI()
}

function getTotal() {
    return total
}

function getCount() {
    var c = 0
    for (var i = 0; i < ITEMS.length; i++) {
        c = c + ITEMS[i].q
    }
    return c
}

function updateUI() {
    document.getElementById("cart-count").innerHTML = getCount()
    document.getElementById("cart-total").innerHTML = "$" + total.toFixed(2)
    if (disc != 0) {
        document.getElementById("discount-badge").style.display = "block"
        document.getElementById("discount-badge").innerHTML = disc + "% OFF"
    } else {
        document.getElementById("discount-badge").style.display = "none"
    }
}
